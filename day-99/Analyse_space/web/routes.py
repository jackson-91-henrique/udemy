from flask import Blueprint, current_app, render_template, request, url_for

from app.consultas import (buscar_lancamentos, estatistica_vazia, estatisticas_por_modelo,
                           missoes_para_analise, organizacoes_mais_ativas, ultimos_lancamentos)
from app.espaco import resumo_analise
from app.models import Modelo

web_bp = Blueprint("web", __name__)

STATUS_VALIDOS = ["Ativo", "Em testes", "Aposentado"]
ORDEM_STATUS = {"Ativo": 0, "Em testes": 1, "Aposentado": 2}


def _modelos_ordenados(estatisticas):
    modelos = Modelo.query.all()
    modelos.sort(key=lambda m: (
        ORDEM_STATUS.get(m.status, 9),
        -(estatisticas.get(m.slug) or estatistica_vazia())["total"],
        m.nome,
    ))
    return modelos


@web_bp.route("/")
def inicio():
    estatisticas = estatisticas_por_modelo()
    modelos = _modelos_ordenados(estatisticas)
    destaques = sorted(
        [m for m in modelos if m.status != "Aposentado"],
        key=lambda m: -estatisticas[m.slug]["total"],
    )[:4]
    resumo = resumo_analise(missoes_para_analise())
    return render_template(
        "index.html",
        modelos=modelos,
        destaques=destaques,
        estatisticas=estatisticas,
        ultimos=ultimos_lancamentos(8),
        resumo=resumo,
    )


@web_bp.route("/foguetes")
def foguetes():
    status = request.args.get("status", "")
    estatisticas = estatisticas_por_modelo()
    todos = _modelos_ordenados(estatisticas)
    contagem = {"todos": len(todos)}
    for opcao in STATUS_VALIDOS:
        contagem[opcao] = sum(1 for m in todos if m.status == opcao)
    modelos = [m for m in todos if m.status == status] if status in STATUS_VALIDOS else todos
    return render_template(
        "foguetes.html",
        modelos=modelos,
        estatisticas=estatisticas,
        status=status if status in STATUS_VALIDOS else "",
        opcoes_status=STATUS_VALIDOS,
        contagem=contagem,
    )


@web_bp.route("/foguetes/<slug>")
def foguete(slug):
    modelo = Modelo.query.filter_by(slug=slug).first_or_404()
    estatisticas = estatisticas_por_modelo().get(slug) or estatistica_vazia()
    recentes = buscar_lancamentos(foguete=slug, por_pagina=10)["itens"]
    return render_template("foguete.html", modelo=modelo, est=estatisticas, recentes=recentes)


@web_bp.route("/lancamentos")
def lancamentos():
    filtros = {
        "q": request.args.get("q", "").strip(),
        "ano_inicio": request.args.get("ano_inicio", type=int),
        "ano_fim": request.args.get("ano_fim", type=int),
        "resultado": request.args.get("resultado", ""),
        "foguete": request.args.get("foguete", ""),
        "organizacao": request.args.get("organizacao", ""),
    }
    pagina = request.args.get("pagina", 1, type=int) or 1
    resultado = buscar_lancamentos(
        termo=filtros["q"],
        ano_inicio=filtros["ano_inicio"],
        ano_fim=filtros["ano_fim"],
        resultado=filtros["resultado"],
        foguete=filtros["foguete"],
        organizacao=filtros["organizacao"],
        pagina=pagina,
        por_pagina=25,
    )
    parametros_atuais = {k: v for k, v in request.args.items() if v}

    def url_pagina(numero):
        parametros = dict(parametros_atuais)
        parametros["pagina"] = numero
        return url_for("web.lancamentos", **parametros)

    return render_template(
        "lancamentos.html",
        resultado=resultado,
        filtros=filtros,
        modelos=Modelo.query.order_by(Modelo.nome).all(),
        organizacoes=organizacoes_mais_ativas(40),
        url_pagina=url_pagina,
    )


@web_bp.route("/analise")
def analise():
    dados = resumo_analise(missoes_para_analise())
    return render_template("analise.html", dados=dados)


@web_bp.route("/sobre")
def sobre():
    resumo = resumo_analise(missoes_para_analise())["resumo"]
    return render_template("sobre.html", resumo=resumo, total_modelos=Modelo.query.count())
