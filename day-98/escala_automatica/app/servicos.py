"""Casos de uso usados pelas rotas da API e das páginas."""
from datetime import date, timedelta

from app.constantes import DIAS_SEMANA, NOMES_AUSENCIA, ORDEM_TURNOS, TURNOS
from app.erros import ServicoErro
from app.extensions import db
from app.models import Ausencia, Medico, Plantao, Troca
from app.regras import avaliar_troca, horas_no_mes, pode_assumir
from app.utils import intervalo_do_mes


# ---------- helpers ----------

def _inteiro(valor, campo):
    try:
        return int(valor)
    except (TypeError, ValueError):
        raise ServicoErro(f"Valor inválido para '{campo}'.", codigo="DADOS_INVALIDOS", status=400)


def _obter_plantao(plantao_id):
    plantao = db.session.get(Plantao, _inteiro(plantao_id, "plantao_id"))
    if plantao is None:
        raise ServicoErro("Plantão não encontrado.", codigo="NAO_ENCONTRADO", status=404)
    return plantao


def _obter_medico(medico_id):
    medico = db.session.get(Medico, _inteiro(medico_id, "medico_id"))
    if medico is None or not medico.ativo:
        raise ServicoErro("Médico não encontrado ou inativo.", codigo="NAO_ENCONTRADO", status=404)
    return medico


def _data_br(data):
    return data.strftime("%d/%m/%Y") if data else None


def _iniciais(nome):
    partes = [p for p in nome.replace(".", " ").split() if p.lower() not in {"dr", "dra"}]
    return "".join(p[0] for p in partes[:2]).upper()


# ---------- serialização ----------

def plantao_para_dict(plantao):
    turno = TURNOS[plantao.tipo]
    return {
        "id": plantao.id,
        "data": plantao.data.isoformat(),
        "data_fmt": plantao.data.strftime("%d/%m"),
        "dia_semana": DIAS_SEMANA[plantao.data.weekday()],
        "tipo": plantao.tipo,
        "nome": turno["nome"],
        "inicio": turno["inicio"],
        "fim": turno["fim"],
        "horas": plantao.horas,
        "medico_id": plantao.medico_id,
        "medico_nome": plantao.medico.nome if plantao.medico else None,
        "status": plantao.status,
        "origem": plantao.origem,
    }


def troca_para_dict(troca):
    return {
        "id": troca.id,
        "data": _data_br(troca.plantao.data) if troca.plantao else None,
        "turno": TURNOS[troca.plantao.tipo]["nome"] if troca.plantao else "",
        "solicitante": troca.solicitante.nome if troca.solicitante else "Vaga aberta",
        "destino": troca.destino.nome if troca.destino else "",
        "status": troca.status,
        "exigiu_senhas": troca.exigiu_senhas,
        "criado_em": troca.criado_em.strftime("%d/%m/%Y %H:%M"),
    }


# ---------- consultas ----------

def escala_do_mes(ano, mes):
    inicio, fim = intervalo_do_mes(ano, mes)
    plantoes = (
        Plantao.query.filter(Plantao.data.between(inicio, fim))
        .order_by(Plantao.data, Plantao.tipo)
        .all()
    )
    dias = []
    for plantao in plantoes:
        iso = plantao.data.isoformat()
        if not dias or dias[-1]["data"] != iso:
            dias.append({
                "data": iso,
                "data_fmt": plantao.data.strftime("%d/%m"),
                "dia_semana": DIAS_SEMANA[plantao.data.weekday()],
                "turnos": [],
            })
        dias[-1]["turnos"].append(plantao_para_dict(plantao))
    for dia in dias:
        dia["turnos"].sort(key=lambda t: ORDEM_TURNOS.index(t["tipo"]))
    return dias


def resumo_do_mes(ano, mes):
    inicio, fim = intervalo_do_mes(ano, mes)
    plantoes = Plantao.query.filter(Plantao.data.between(inicio, fim)).all()
    return {
        "total": len(plantoes),
        "vagas_abertas": sum(1 for p in plantoes if p.medico_id is None),
        "confirmados": sum(1 for p in plantoes if p.status == "confirmado"),
        "propostos": sum(1 for p in plantoes if p.status == "proposto"),
        "horas_total": sum(p.horas for p in plantoes if p.medico_id is not None),
        "medicos_ativos": Medico.query.filter_by(ativo=True).count(),
    }


def estatisticas_medicos(ano, mes):
    inicio, fim = intervalo_do_mes(ano, mes)
    hoje = date.today()
    resultado = []
    for medico in Medico.query.filter_by(ativo=True).order_by(Medico.nome).all():
        plantoes = Plantao.query.filter(Plantao.medico_id == medico.id).order_by(Plantao.data).all()
        do_mes = [p for p in plantoes if inicio <= p.data <= fim]
        passados = [p for p in plantoes if p.data < hoje]
        futuros = [p for p in plantoes if p.data >= hoje]
        ultimo = passados[-1].data if passados else None
        proximo = futuros[0].data if futuros else None
        ausencias = Ausencia.query.filter_by(medico_id=medico.id).order_by(Ausencia.inicio).all()
        resultado.append({
            "id": medico.id,
            "nome": medico.nome,
            "crm": medico.crm,
            "especialidade": medico.especialidade,
            "iniciais": _iniciais(medico.nome),
            "horas_mes": sum(p.horas for p in do_mes),
            "plantoes_mes": len(do_mes),
            "horas_total": sum(p.horas for p in plantoes),
            "ultimo_plantao": _data_br(ultimo),
            "folga_dias": (hoje - ultimo).days if ultimo else None,
            "proximo_plantao": _data_br(proximo),
            "ausencias": [
                {"tipo": NOMES_AUSENCIA.get(a.tipo, a.tipo), "inicio": _data_br(a.inicio), "fim": _data_br(a.fim)}
                for a in ausencias
            ],
        })
    return resultado


def candidatos_para_plantao(plantao_id):
    plantao = _obter_plantao(plantao_id)
    lista = []
    for medico in Medico.query.filter_by(ativo=True).order_by(Medico.nome).all():
        if medico.id == plantao.medico_id:
            continue
        avaliacao = avaliar_troca(plantao, medico)
        lista.append({
            "id": medico.id,
            "nome": medico.nome,
            "crm": medico.crm,
            "horas_mes": horas_no_mes(medico.id, plantao.data),
            "permitido": avaliacao["permitido"],
            "exige_senhas": avaliacao["exige_senhas"],
            "motivos": avaliacao["motivos"],
        })
    lista.sort(key=lambda c: (not c["permitido"], c["horas_mes"], c["nome"]))
    return lista


def historico_trocas(limite=30):
    return Troca.query.order_by(Troca.criado_em.desc(), Troca.id.desc()).limit(limite).all()


def opcoes_trocas_futuras(dias=60):
    hoje = date.today()
    plantoes = (
        Plantao.query.filter(
            Plantao.data >= hoje,
            Plantao.data <= hoje + timedelta(days=dias),
            Plantao.medico_id.isnot(None),
        )
        .order_by(Plantao.data, Plantao.tipo)
        .all()
    )
    return [
        {"id": p.id, "rotulo": f"{p.data:%d/%m} · {TURNOS[p.tipo]['nome']} · {p.medico.nome}"}
        for p in plantoes
    ]


# ---------- comandos ----------

def ajustar_plantao(plantao_id, medico_id):
    plantao = _obter_plantao(plantao_id)
    if medico_id in (None, ""):
        plantao.medico_id = None
    else:
        medico = _obter_medico(medico_id)
        permitido, motivo = pode_assumir(medico.id, plantao.data, excluir_id=plantao.id)
        if not permitido:
            raise ServicoErro(
                f"{medico.nome} não pode assumir este plantão.",
                codigo="REGRA_DESCANSO",
                motivos=[motivo],
            )
        plantao.medico_id = medico.id
    plantao.origem = "manual"
    db.session.commit()
    return plantao


def confirmar_escala(ano, mes):
    inicio, fim = intervalo_do_mes(ano, mes)
    atualizados = (
        Plantao.query.filter(
            Plantao.data.between(inicio, fim),
            Plantao.status == "proposto",
            Plantao.medico_id.isnot(None),
        ).update({Plantao.status: "confirmado"}, synchronize_session="fetch")
    )
    db.session.commit()
    return atualizados


def executar_troca(plantao_id, destino_id, senha_origem=None, senha_destino=None):
    plantao = _obter_plantao(plantao_id)
    destino = _obter_medico(destino_id)
    if plantao.data < date.today():
        raise ServicoErro(
            "Este plantão já aconteceu e não pode ser trocado.",
            codigo="PLANTAO_PASSADO",
            status=422,
        )

    avaliacao = avaliar_troca(plantao, destino)
    if not avaliacao["permitido"]:
        raise ServicoErro(
            "A troca não é permitida pelas regras de descanso.",
            codigo="REGRA_DESCANSO",
            motivos=avaliacao["motivos"],
        )

    origem = db.session.get(Medico, plantao.medico_id) if plantao.medico_id else None
    if avaliacao["exige_senhas"]:
        if not (senha_origem and senha_destino):
            raise ServicoErro(
                "Esta troca exige a senha dos dois médicos (acordo mútuo).",
                codigo="SENHAS_NECESSARIAS",
                motivos=avaliacao["motivos"],
                extra={"exige_senhas": True},
            )
        if not (origem.verificar_senha(senha_origem) and destino.verificar_senha(senha_destino)):
            raise ServicoErro("Senha incorreta. A troca não foi realizada.", codigo="SENHA_INVALIDA", status=403)

    troca = Troca(
        plantao_id=plantao.id,
        solicitante_id=origem.id if origem else None,
        destino_id=destino.id,
        status="aprovada",
        exigiu_senhas=avaliacao["exige_senhas"],
    )
    plantao.medico_id = destino.id
    plantao.origem = "troca"
    db.session.add(troca)
    db.session.commit()
    return troca


