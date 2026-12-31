from datetime import date, timedelta

import pytest

from app.automacao import gerar_escala
from app.constantes import DEMANDA_POR_DIA
from app.erros import ServicoErro
from app.extensions import db
from app.models import Ausencia, Plantao
from app.regras import pode_assumir
from app.servicos import (
    ajustar_plantao,
    candidatos_para_plantao,
    confirmar_escala,
    escala_do_mes,
    executar_troca,
)

JANEIRO = date(2027, 1, 10)


def criar_plantao(medico, data, tipo="normal", status="confirmado"):
    horas = {"normal": 8, "longo": 12, "noturno": 12}[tipo]
    plantao = Plantao(data=data, tipo=tipo, horas=horas, medico_id=medico.id,
                      status=status, origem="automatico")
    db.session.add(plantao)
    db.session.commit()
    return plantao


def test_regra_de_descanso_de_dois_dias(medicos):
    medico = medicos[0]
    criar_plantao(medico, JANEIRO - timedelta(days=1))  # dia 09/01
    assert pode_assumir(medico.id, date(2027, 1, 11))[0] is False  # 2 dias depois: bloqueado
    assert pode_assumir(medico.id, date(2027, 1, 12))[0] is True   # 3 dias depois: liberado


def test_troca_exige_senhas_quando_destino_trabalhou_nos_ultimos_3_dias(medicos):
    origem, destino = medicos[0], medicos[1]
    plantao = criar_plantao(origem, JANEIRO)
    criar_plantao(destino, JANEIRO - timedelta(days=3))

    with pytest.raises(ServicoErro) as exc:
        executar_troca(plantao.id, destino.id)
    assert exc.value.codigo == "SENHAS_NECESSARIAS"

    with pytest.raises(ServicoErro) as exc:
        executar_troca(plantao.id, destino.id, "senha-errada", "123456")
    assert exc.value.codigo == "SENHA_INVALIDA"

    troca = executar_troca(plantao.id, destino.id, "123456", "123456")
    assert troca.status == "aprovada"
    assert troca.exigiu_senhas is True
    assert db.session.get(Plantao, plantao.id).medico_id == destino.id


def test_troca_bloqueada_se_destino_trabalhou_na_vespera(medicos):
    origem, destino = medicos[0], medicos[1]
    plantao = criar_plantao(origem, JANEIRO)
    criar_plantao(destino, JANEIRO - timedelta(days=1))
    with pytest.raises(ServicoErro) as exc:
        executar_troca(plantao.id, destino.id, "123456", "123456")
    assert exc.value.codigo == "REGRA_DESCANSO"


def test_gerar_escala_respeita_descanso_e_cobre_todas_as_vagas(medicos):
    resumo = gerar_escala(2027, 3)
    assert resumo["criados"] == sum(DEMANDA_POR_DIA.values()) * 31
    assert resumo["descobertos"] == 0

    por_medico = {}
    for p in Plantao.query.filter(Plantao.medico_id.isnot(None)).order_by(Plantao.data).all():
        por_medico.setdefault(p.medico_id, []).append(p.data)
    for datas in por_medico.values():
        for antes, depois in zip(datas, datas[1:]):
            assert (depois - antes).days > 2


def test_gerar_escala_respeita_ferias(medicos):
    db.session.add(Ausencia(medico=medicos[0], tipo="ferias",
                            inicio=date(2027, 3, 5), fim=date(2027, 3, 15)))
    db.session.commit()
    gerar_escala(2027, 3)
    conflitos = Plantao.query.filter(
        Plantao.medico_id == medicos[0].id,
        Plantao.data >= date(2027, 3, 5),
        Plantao.data <= date(2027, 3, 15),
    ).count()
    assert conflitos == 0


def test_gerar_nao_apaga_plantoes_confirmados(medicos):
    gerar_escala(2027, 4)
    confirmar_escala(2027, 4)
    confirmados_antes = Plantao.query.filter_by(status="confirmado").count()
    gerar_escala(2027, 4)
    assert Plantao.query.filter_by(status="confirmado").count() == confirmados_antes


def test_confirmar_escala_marca_plantoes_com_medico(medicos):
    gerar_escala(2027, 5)
    assert confirmar_escala(2027, 5) > 0
    assert Plantao.query.filter_by(status="proposto").filter(Plantao.medico_id.isnot(None)).count() == 0


def test_ajuste_manual_bloqueia_quem_nao_pode_assumir(medicos):
    criar_plantao(medicos[0], JANEIRO)
    alvo = criar_plantao(medicos[1], JANEIRO + timedelta(days=1))
    with pytest.raises(ServicoErro) as exc:
        ajustar_plantao(alvo.id, medicos[0].id)
    assert exc.value.codigo == "REGRA_DESCANSO"
    assert ajustar_plantao(alvo.id, medicos[2].id).medico_id == medicos[2].id


def test_candidatos_marcam_bloqueados_e_ordenam_permitidos_primeiro(medicos):
    criar_plantao(medicos[0], JANEIRO)
    alvo = criar_plantao(medicos[1], JANEIRO + timedelta(days=10))
    criar_plantao(medicos[2], JANEIRO + timedelta(days=9))  # vizinho do alvo: bloqueado
    lista = candidatos_para_plantao(alvo.id)
    bloqueados = {c["nome"] for c in lista if not c["permitido"]}
    assert medicos[2].nome in bloqueados
    assert medicos[1].nome not in {c["nome"] for c in lista}
    assert lista[0]["permitido"] is True


def test_escala_do_mes_agrupa_por_dia(medicos):
    gerar_escala(2027, 6)
    dias = escala_do_mes(2027, 6)
    assert len(dias) == 30
    assert all(len(d["turnos"]) == sum(DEMANDA_POR_DIA.values()) for d in dias)


def test_regenerar_preserva_ajuste_manual(medicos):
    gerar_escala(2027, 10)
    plantao = Plantao.query.filter(Plantao.data == date(2027, 10, 5), Plantao.tipo == "normal").one()
    livre = next(
        m for m in medicos
        if m.id != plantao.medico_id and pode_assumir(m.id, plantao.data)[0]
    )
    ajustar_plantao(plantao.id, livre.id)

    gerar_escala(2027, 10)

    atualizado = db.session.get(Plantao, plantao.id)
    assert atualizado is not None
    assert atualizado.medico_id == livre.id
    assert atualizado.origem == "manual"


def test_troca_de_plantao_ja_realizado_e_bloqueada(medicos):
    passado = date.today() - timedelta(days=5)
    plantao = criar_plantao(medicos[0], passado)
    with pytest.raises(ServicoErro) as exc:
        executar_troca(plantao.id, medicos[1].id, "123456", "123456")
    assert exc.value.codigo == "PLANTAO_PASSADO"
    assert db.session.get(Plantao, plantao.id).medico_id == medicos[0].id
