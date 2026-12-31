import numpy as np
import pytest

from app.config import Config
from app.services import analise
from app.services.dados import carregar_dados

DATA_DIR = str(Config.DATA_DIR)


@pytest.fixture(scope="module")
def dados():
    return carregar_dados(DATA_DIR)


def test_destaques_numeros_principais(dados):
    d = analise.destaques(dados)
    assert d["total_mortes"] == 2535
    assert d["percentual_homens"] == 95.8
    assert d["cidade_mais_mortes"] == {"cidade": "Los Angeles", "estado": "CA", "mortes": 39}
    assert d["estado_mais_mortes"]["estado"] == "CA"
    assert d["correlacao_pobreza_ensino"] < -0.8
    assert d["periodo"] == {"inicio": "02/01/2015", "fim": "31/07/2017"}
    assert d["mes_maximo"]["rotulo"] == "07/2015"
    assert set(d["mediana_idade_por_raca"]) == {"Branca", "Negra", "Hispânica"}


def test_pobreza_e_ensino_ordenados(dados):
    pobreza = [i["valor"] for i in analise.pobreza_por_estado(dados)["itens"]]
    assert pobreza == sorted(pobreza, reverse=True)
    ensino = [i["valor"] for i in analise.ensino_por_estado(dados)["itens"]]
    assert ensino == sorted(ensino)


def test_mortes_por_raca_e_genero_somam_o_total(dados):
    raca = analise.mortes_por_raca(dados)
    assert raca["total"] == 2535
    assert sum(i["mortes"] for i in raca["itens"]) == 2535
    genero = analise.mortes_por_genero(dados)
    assert sum(i["mortes"] for i in genero["itens"]) == 2535


def test_armas_categorias_somam_o_total(dados):
    armas = analise.armas(dados)
    assert sum(c["mortes"] for c in armas["categorias"]) == 2535
    assert 0 < armas["percentual_armado"] <= 100
    assert armas["tipos"][0]["arma"] == "Arma de fogo"


def test_idade_histograma_e_mediana(dados):
    h = analise.idade_histograma(dados)
    assert h["n"] == 2458
    assert len(h["bordas"]) == len(h["densidade"]) == 20
    assert h["mediana"] == 34.0
    assert len(h["kde"]["x"]) == len(h["kde"]["y"]) == 101


def test_kde_integra_perto_de_um():
    amostra = np.random.default_rng(0).normal(50, 10, 500)
    grade, densidade = analise._kde(amostra, 0, 100, pontos=401)
    area = np.trapezoid(densidade, grade)
    assert abs(area - 1) < 0.05


def test_taxa_raca_nas_10_cidades(dados):
    resultado = analise.taxa_raca_top_cidades(dados)
    assert len(resultado["cidades"]) == 10
    assert resultado["cidades"][0] == "Los Angeles (CA)"
    assert all(len(linha) == 5 for linha in resultado["matriz"])
    assert all(detalhe["censo_encontrado"] for detalhe in resultado["detalhes"])


def test_mapa_correlacao_no_intervalo_valido(dados):
    mapa = analise.mapa_estados(dados)
    assert -1 <= mapa["correlacao_mortes_pobreza"] <= 1
    assert len(mapa["top10_mortes"]) == 10
    assert len(mapa["estados"]) == 51


def test_tendencia_mensal_fecha_com_o_total(dados):
    t = analise.tendencia_mensal(dados)
    assert sum(t["mortes"]) == 2535
    assert len(t["meses"]) == len(t["mortes"]) == len(t["media_movel_3"]) == 31
    assert sum(a["mortes"] for a in t["anual"]) == 2535
