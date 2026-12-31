from flask import jsonify, request

from api import api_bp
from app.automacao import gerar_escala
from app.cadastro import alterar_senha_medico, cadastrar_medico, medico_para_dict, remover_medico
from app.erros import ServicoErro
from app.models import Medico
from app.servicos import (
    ajustar_plantao,
    candidatos_para_plantao,
    confirmar_escala,
    escala_do_mes,
    estatisticas_medicos,
    executar_troca,
    historico_trocas,
    plantao_para_dict,
    troca_para_dict,
)
from app.utils import ler_ano_mes


@api_bp.errorhandler(ServicoErro)
def erro_de_servico(erro):
    return jsonify(erro.to_dict()), erro.status


def _corpo():
    return request.get_json(silent=True) or {}


@api_bp.get("/medicos")
def listar_medicos():
    medicos = Medico.query.filter_by(ativo=True).order_by(Medico.nome).all()
    return jsonify([medico_para_dict(m) for m in medicos])


@api_bp.post("/medicos")
def api_cadastrar_medico():
    medico = cadastrar_medico(_corpo())
    return jsonify(medico_para_dict(medico)), 201


@api_bp.post("/medicos/<int:medico_id>/senha")
def api_alterar_senha(medico_id):
    alterar_senha_medico(medico_id, _corpo())
    return jsonify({"mensagem": "Senha alterada com sucesso."})


@api_bp.delete("/medicos/<int:medico_id>")
def api_remover_medico(medico_id):
    return jsonify(remover_medico(medico_id))


@api_bp.get("/escala")
def obter_escala():
    ano, mes = ler_ano_mes(request.args)
    return jsonify({"ano": ano, "mes": mes, "dias": escala_do_mes(ano, mes)})


@api_bp.post("/escala/gerar")
def api_gerar_escala():
    ano, mes = ler_ano_mes(_corpo())
    resumo = gerar_escala(ano, mes)
    return jsonify({"resumo": resumo, "dias": escala_do_mes(ano, mes)})


@api_bp.post("/escala/confirmar")
def api_confirmar_escala():
    ano, mes = ler_ano_mes(_corpo())
    return jsonify({"ano": ano, "mes": mes, "confirmados": confirmar_escala(ano, mes)})


@api_bp.patch("/plantoes/<int:plantao_id>")
def api_ajustar_plantao(plantao_id):
    plantao = ajustar_plantao(plantao_id, _corpo().get("medico_id"))
    return jsonify(plantao_para_dict(plantao))


@api_bp.get("/plantoes/<int:plantao_id>/candidatos")
def api_candidatos(plantao_id):
    return jsonify(candidatos_para_plantao(plantao_id))


@api_bp.get("/trocas")
def api_listar_trocas():
    return jsonify([troca_para_dict(t) for t in historico_trocas()])


@api_bp.post("/trocas")
def api_criar_troca():
    corpo = _corpo()
    troca = executar_troca(
        corpo.get("plantao_id"),
        corpo.get("destino_id"),
        corpo.get("senha_origem"),
        corpo.get("senha_destino"),
    )
    return jsonify(troca_para_dict(troca)), 201


@api_bp.get("/estatisticas")
def api_estatisticas():
    ano, mes = ler_ano_mes(request.args)
    return jsonify(estatisticas_medicos(ano, mes))
