from flask import Blueprint, current_app, jsonify, request

from app.consultas import (buscar_lancamentos, estatisticas_por_modelo,
                           missoes_para_analise, organizacoes_mais_ativas)
from app.espaco import resumo_analise
from app.extensions import db
from app.models import Lancamento, Modelo

api_bp = Blueprint("api", __name__)

ORDEM_STATUS = {"Ativo": 0, "Em testes": 1, "Aposentado": 2}


def _iso(valor):
    return valor.isoformat() if valor else None


def modelo_json(modelo, estatisticas):
    return {
        "slug": modelo.slug,
        "nome": modelo.nome,
        "fabricante": modelo.fabricante,
        "pais": modelo.pais,
        "status": modelo.status,
        "altura_m": modelo.altura_m,
        "diametro_m": modelo.diametro_m,
        "massa_kg": modelo.massa_kg,
        "empuxo_kn": modelo.empuxo_kn,
        "carga_util_leo_kg": modelo.carga_util_leo_kg,
        "estagios": modelo.estagios,
        "descricao": modelo.descricao,
        "cor": modelo.cor,
        "imagem": f"/static/fotos/{modelo.imagem}",
        "total_lancamentos": estatisticas["total"],
        "sucessos": estatisticas["sucessos"],
        "taxa_sucesso_pct": estatisticas["taxa_sucesso_pct"],
        "primeiro_lancamento": _iso(estatisticas["primeiro"]),
        "ultimo_lancamento": _iso(estatisticas["ultimo"]),
    }


def lancamento_json(lancamento):
    return {
        "id": lancamento.id,
        "data": _iso(lancamento.data),
        "organizacao": lancamento.organizacao,
        "pais": lancamento.pais,
        "local": lancamento.local,
        "foguete": lancamento.foguete,
        "missao": lancamento.missao,
        "resultado": lancamento.status_missao,
        "status_foguete": lancamento.status_foguete,
        "preco_milhoes": lancamento.preco_milhoes,
        "modelo": lancamento.modelo.slug if lancamento.modelo else None,
        "fonte": lancamento.fonte,
    }


@api_bp.errorhandler(404)
def recurso_nao_encontrado(erro):
    return jsonify({"erro": "Recurso não encontrado."}), 404


@api_bp.errorhandler(405)
def metodo_nao_permitido(erro):
    return jsonify({"erro": "Método não permitido nesta rota."}), 405


@api_bp.get("/health")
def saude():
    return jsonify({"status": "ok", "app": "Analyse space"})


@api_bp.get("/foguetes")
def listar_foguetes():
    status = request.args.get("status", "")
    estatisticas = estatisticas_por_modelo()
    modelos = Modelo.query.all()
    if status:
        modelos = [m for m in modelos if m.status == status]
    modelos.sort(key=lambda m: (ORDEM_STATUS.get(m.status, 9), m.nome))
    return jsonify([modelo_json(m, estatisticas.get(m.slug, _vazio())) for m in modelos])


@api_bp.get("/foguetes/<slug>")
def detalhar_foguete(slug):
    modelo = Modelo.query.filter_by(slug=slug).first()
    if modelo is None:
        return jsonify({"erro": "Foguete não encontrado."}), 404
    estatisticas = estatisticas_por_modelo().get(slug, _vazio())
    dados = modelo_json(modelo, estatisticas)
    recentes = buscar_lancamentos(foguete=slug, por_pagina=10)["itens"]
    dados["ultimos_lancamentos"] = [lancamento_json(item) for item in recentes]
    return jsonify(dados)


@api_bp.get("/lancamentos")
def listar_lancamentos():
    por_pagina = min(max(request.args.get("por_pagina", 25, type=int) or 25, 1), 100)
    resultado = buscar_lancamentos(
        termo=request.args.get("q", ""),
        ano_inicio=request.args.get("ano_inicio", type=int),
        ano_fim=request.args.get("ano_fim", type=int),
        resultado=request.args.get("resultado", ""),
        foguete=request.args.get("foguete", ""),
        organizacao=request.args.get("organizacao", ""),
        pagina=request.args.get("pagina", 1, type=int) or 1,
        por_pagina=por_pagina,
    )
    return jsonify({
        "total": resultado["total"],
        "pagina": resultado["pagina"],
        "paginas": resultado["paginas"],
        "itens": [lancamento_json(item) for item in resultado["itens"]],
    })


@api_bp.get("/lancamentos/<int:lancamento_id>")
def detalhar_lancamento(lancamento_id):
    lancamento = db.session.get(Lancamento, lancamento_id)
    if lancamento is None:
        return jsonify({"erro": "Lançamento não encontrado."}), 404
    return jsonify(lancamento_json(lancamento))


@api_bp.get("/organizacoes")
def listar_organizacoes():
    return jsonify(organizacoes_mais_ativas())


@api_bp.get("/analise/resumo")
def analise_resumo():
    return jsonify(resumo_analise(missoes_para_analise()))


def _vazio():
    return {"total": 0, "sucessos": 0, "taxa_sucesso_pct": None, "primeiro": None, "ultimo": None}
