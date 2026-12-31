"""Geração automática da escala de plantões.

Estratégia gulosa com regras, dia a dia:
- Para cada turno que falta cobrir, escolhe o médico elegível com:
  1) menos horas já programadas no mês (equilíbrio de carga);
  2) mais dias de folga desde o último plantão (descanso);
  3) ordem alfabética (desempate determinístico).
- Sem médico elegível, o plantão fica como "vaga aberta" para ajuste manual.
- Ao gerar de novo, só as propostas automáticas são refeitas; ajustes manuais e trocas são mantidos.
"""
from datetime import timedelta

from app.constantes import DEMANDA_POR_DIA, TURNOS
from app.extensions import db
from app.models import Medico, Plantao
from app.regras import dias_desde_ultimo_plantao, horas_no_mes, pode_assumir
from app.utils import intervalo_do_mes


def _ordem_de_preenchimento():
    # Turnos mais longos primeiro: são os mais difíceis de cobrir.
    return sorted(DEMANDA_POR_DIA.items(), key=lambda item: -TURNOS[item[0]]["horas"])


def _escolher_medico(medicos, dia):
    candidatos = []
    for medico in medicos:
        permitido, _ = pode_assumir(medico.id, dia)
        if not permitido:
            continue
        chave = (
            horas_no_mes(medico.id, dia),
            -dias_desde_ultimo_plantao(medico.id, dia),
            medico.nome,
        )
        candidatos.append((chave, medico))
    if not candidatos:
        return None
    candidatos.sort(key=lambda item: item[0])
    return candidatos[0][1]


def gerar_escala(ano, mes):
    inicio, fim = intervalo_do_mes(ano, mes)
    # Remove só as propostas geradas automaticamente. Confirmados, trocas e ajustes
    # manuais são preservados e entram na contagem de turnos já ocupados.
    Plantao.query.filter(
        Plantao.data.between(inicio, fim),
        Plantao.status == "proposto",
        Plantao.origem == "automatico",
    ).delete()
    db.session.flush()

    medicos = Medico.query.filter_by(ativo=True).order_by(Medico.nome).all()
    criados = 0
    descobertos = 0
    dia = inicio
    while dia <= fim:
        for tipo, quantidade in _ordem_de_preenchimento():
            ocupados = Plantao.query.filter_by(data=dia, tipo=tipo).count()
            for _ in range(quantidade - ocupados):
                medico = _escolher_medico(medicos, dia)
                db.session.add(Plantao(
                    data=dia,
                    tipo=tipo,
                    horas=TURNOS[tipo]["horas"],
                    medico_id=medico.id if medico else None,
                    status="proposto",
                    origem="automatico",
                ))
                db.session.flush()
                criados += 1
                if medico is None:
                    descobertos += 1
        dia += timedelta(days=1)

    db.session.commit()
    return {"ano": ano, "mes": mes, "criados": criados, "descobertos": descobertos}
