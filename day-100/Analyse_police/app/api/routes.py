"""Rotas JSON. Os nomes dos gráficos (chaves de GRAFICOS) são usados também no JavaScript."""
from __future__ import annotations

from flask import Blueprint, current_app, jsonify

from ..services import analise
from ..services.dados import carregar_dados

bp = Blueprint("api", __name__)

GRAFICOS = {
    "pobreza-estados": analise.pobreza_por_estado,
    "ensino-estados": analise.ensino_por_estado,
    "pobreza-ensino-linha": analise.pobreza_ensino_linha,
    "pobreza-ensino-dispersao": analise.pobreza_ensino_dispersao,
    "composicao-racial": analise.composicao_racial,
    "mortes-raca": analise.mortes_por_raca,
    "mortes-genero": analise.mortes_por_genero,
    "idade-modo-genero": analise.idade_por_modo_genero,
    "armas": analise.armas,
    "idade-histograma": analise.idade_histograma,
    "idade-raca": analise.idade_kde_raca,
    "doenca-mental": analise.doenca_mental,
    "top-cidades": analise.top_cidades,
    "raca-cidades": analise.taxa_raca_top_cidades,
    "mapa-estados": analise.mapa_estados,
    "tendencia-mensal": analise.tendencia_mensal,
}


def _dados():
    return carregar_dados(str(current_app.config["DATA_DIR"]))


@bp.get("/resumo")
def resumo():
    return jsonify(analise.destaques(_dados()))


@bp.get("/graficos/<nome>")
def grafico(nome: str):
    funcao = GRAFICOS.get(nome)
    if funcao is None:
        return (
            jsonify({"erro": f"Gráfico '{nome}' não existe.", "disponiveis": sorted(GRAFICOS)}),
            404,
        )
    return jsonify(funcao(_dados()))
