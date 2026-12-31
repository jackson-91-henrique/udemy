import numpy as np
import pandas as pd

from app.config import Config
from app.services.dados import _numero, carregar_dados, categoria_arma, chave_lugar

DATA_DIR = str(Config.DATA_DIR)


def test_chave_lugar_remove_sufixos_do_censo():
    assert chave_lugar("Baltimore city") == ("baltimore", 0)
    assert chave_lugar("Abanda CDP") == ("abanda", 1)
    assert chave_lugar("Juneau city and borough") == ("juneau", 0)
    # Só o último sufixo sai: "Carson City" continua com "carson city".
    assert chave_lugar("Carson City city") == ("carson city", 0)


def test_chave_lugar_prefere_city_a_village():
    assert chave_lugar("Baltimore city")[1] < chave_lugar("Baltimore village")[1]


def test_numero_trata_marcadores_do_censo():
    serie = pd.Series(["1,234", "-", "(X)", "250,000+", "12.5", None])
    resultado = _numero(serie)
    assert resultado.iloc[0] == 1234
    assert resultado.iloc[4] == 12.5
    assert resultado.iloc[1:4].isna().all()
    assert pd.isna(resultado.iloc[5])


def test_categoria_arma():
    assert categoria_arma("gun") == "Arma de fogo"
    assert categoria_arma("gun and knife") == "Arma de fogo"
    assert categoria_arma("unarmed") == "Desarmado"
    assert categoria_arma("undetermined") == "Indeterminado"
    assert categoria_arma(np.nan) == "Indeterminado"
    assert categoria_arma("toy weapon") == "Arma de brinquedo"
    assert categoria_arma("vehicle") == "Veículo"
    assert categoria_arma("knife") == "Arma branca / objeto"
    assert categoria_arma("Taser") == "Outros meios"


def test_dados_carregados_com_contagens_conhecidas():
    dados = carregar_dados(DATA_DIR)
    assert len(dados.fatalidades) == 2535
    assert dados.fatalidades["data"].notna().all()
    assert dados.fatalidades["data"].dt.year.min() == 2015
    assert dados.fatalidades["data"].dt.year.max() == 2017
    assert len(dados.lugares) == 29329
    assert len(dados.estados) == 51
    assert {"CA", "TX", "DC"} <= set(dados.estados.index)


def test_cidades_sem_chaves_duplicadas():
    dados = carregar_dados(DATA_DIR)
    assert not dados.cidades.index.duplicated().any()


def test_pobreza_disponivel_para_quase_todos_os_estados():
    dados = carregar_dados(DATA_DIR)
    assert dados.estados["pobreza"].notna().sum() >= 50


def test_cruzamento_de_cidades_acima_de_85_por_cento():
    dados = carregar_dados(DATA_DIR)
    f = dados.fatalidades
    chaves = set(dados.cidades.index)
    casam = [(e, c) in chaves for e, c in zip(f["estado"], f["chave_cidade"])]
    assert sum(casam) / len(casam) > 0.85
