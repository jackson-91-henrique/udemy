"""Regras de negócio da escala.

Regra 1 (descanso mínimo): quem trabalhou nos 2 dias antes ou depois de um
plantão não pode assumir outro. Bloqueio rígido, mesmo com senha.

Regra 2 (alerta de troca): se algum médico envolvido na troca trabalhou nos
últimos 3 dias, a troca só é aceita com a senha dos DOIS médicos.
"""
from datetime import timedelta

from sqlalchemy import func

from app.constantes import DIAS_ALERTA_TROCA, DIAS_DESCANSO
from app.extensions import db
from app.models import Ausencia, Plantao
from app.utils import intervalo_do_mes


def _plantoes_na_janela(medico_id, data, dias_antes, dias_depois, excluir_id=None):
    consulta = Plantao.query.filter(
        Plantao.medico_id == medico_id,
        Plantao.data >= data - timedelta(days=dias_antes),
        Plantao.data <= data + timedelta(days=dias_depois),
    )
    if excluir_id is not None:
        consulta = consulta.filter(Plantao.id != excluir_id)
    return consulta.order_by(Plantao.data).all()


def esta_ausente(medico_id, data):
    return Ausencia.query.filter(
        Ausencia.medico_id == medico_id,
        Ausencia.inicio <= data,
        Ausencia.fim >= data,
    ).first() is not None


def pode_assumir(medico_id, data, excluir_id=None):
    """Retorna (True, None) ou (False, motivo)."""
    if esta_ausente(medico_id, data):
        return False, "médico em férias ou afastamento nesta data"
    conflitos = _plantoes_na_janela(medico_id, data, DIAS_DESCANSO, DIAS_DESCANSO, excluir_id)
    if conflitos:
        datas = ", ".join(c.data.strftime("%d/%m") for c in conflitos)
        return False, f"descanso mínimo de {DIAS_DESCANSO} dias: já trabalha em {datas}"
    return True, None


def exige_senhas(medico_id, data):
    """True se o médico trabalhou nos últimos 3 dias antes da data."""
    return bool(_plantoes_na_janela(medico_id, data, DIAS_ALERTA_TROCA, -1))


def avaliar_troca(plantao, destino):
    """Avalia se 'destino' pode assumir o plantão e se exige senhas."""
    if plantao.medico_id is not None and plantao.medico_id == destino.id:
        return {"permitido": False, "exige_senhas": False,
                "motivos": ["este plantão já está com este médico"]}

    permitido, motivo = pode_assumir(destino.id, plantao.data, excluir_id=plantao.id)
    if not permitido:
        return {"permitido": False, "exige_senhas": False, "motivos": [motivo]}

    exige = False
    if plantao.medico_id is not None:
        exige = exige_senhas(plantao.medico_id, plantao.data) or exige_senhas(destino.id, plantao.data)

    motivos = []
    if exige:
        motivos.append("alguém da troca trabalhou nos últimos 3 dias: exige a senha dos dois médicos")
    return {"permitido": True, "exige_senhas": exige, "motivos": motivos}


def horas_no_mes(medico_id, data):
    inicio, fim = intervalo_do_mes(data.year, data.month)
    total = (
        db.session.query(func.coalesce(func.sum(Plantao.horas), 0))
        .filter(Plantao.medico_id == medico_id, Plantao.data.between(inicio, fim))
        .scalar()
    )
    return int(total or 0)


def dias_desde_ultimo_plantao(medico_id, data):
    anterior = (
        Plantao.query.filter(Plantao.medico_id == medico_id, Plantao.data < data)
        .order_by(Plantao.data.desc())
        .first()
    )
    return (data - anterior.data).days if anterior else 999
