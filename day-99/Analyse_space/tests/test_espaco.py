from datetime import datetime

from app.espaco import ler_csv, ler_data, ler_preco, pais_de, resumo_analise
from config import Config


def test_le_os_dois_formatos_de_data():
    assert ler_data("Fri Aug 07, 2020 05:12 UTC") == datetime(2020, 8, 7, 5, 12)
    assert ler_data("Thu Aug 29, 2019") == datetime(2019, 8, 29)
    assert ler_data("texto qualquer") is None
    assert ler_data("Thu Feb 30, 2019") is None


def test_corrige_locais_que_nao_sao_paises():
    assert pais_de("Site 200/39, Baikonur Cosmodrome, Kazakhstan") == "Kazakhstan"
    assert pais_de("Yellow Sea") == "China"
    assert pais_de("Barents Sea") == "Russia"
    assert pais_de("Pacific Missile Range Facility") == "USA"


def test_converte_preco_com_virgula_de_milhar():
    assert ler_preco("5,000.0") == 5000.0
    assert ler_preco("29.75") == 29.75
    assert ler_preco("") is None


def test_csv_combinado_tem_todos_os_lancamentos_e_fontes():
    registros = ler_csv(Config.CAMINHO_LANCAMENTOS)
    assert len(registros) == 5820
    fontes = {r["fonte"] for r in registros}
    assert any(f.startswith("nextspaceflight") for f in fontes)
    assert any("GCAT" in f for f in fontes)
    assert any("Jackson Pope" in f for f in fontes)


def test_resumo_bate_com_a_base_combinada():
    registros = ler_csv(Config.CAMINHO_LANCAMENTOS)
    dados = resumo_analise(registros)
    resumo = dados["resumo"]
    assert resumo["total_lancamentos"] == 5820
    assert resumo["primeiro_ano"] == 1957
    assert resumo["ultimo_ano"] == 2026
    assert resumo["lancamentos_ultimo_ano"] == 312
    assert resumo["taxa_sucesso_pct"] == 91.4
    assert dados["top_organizacoes"][0]["nome"] == "RVSN USSR"
    assert sum(dados["meses"]["lancamentos"]) == 5820
    assert sum(dados["anos"]["lancamentos"]) == 5820


def test_series_anuais_tem_o_mesmo_tamanho():
    anos = resumo_analise(ler_csv(Config.CAMINHO_LANCAMENTOS))["anos"]
    tamanho = len(anos["rotulos"])
    for chave in ["lancamentos", "eua", "urss", "taxa_falha_pct", "preco_medio"]:
        assert len(anos[chave]) == tamanho, chave


def test_falhas_por_decada_somam_o_total():
    dados = resumo_analise(ler_csv(Config.CAMINHO_LANCAMENTOS))
    assert sum(linha["lancamentos"] for linha in dados["falhas_por_decada"]) == 5820
