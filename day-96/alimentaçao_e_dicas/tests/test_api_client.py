"""Testes do cliente da API (sem internet: a sessão HTTP é falsa)."""
import pytest
import requests

from app.api import ApiError, OpenFoodFactsClient, normalizar_produto
from app.utils import formatar_numero
from tests.dados import PRODUTO_BRUTO


class RespostaFalsa:
    def __init__(self, dados=None, status=200):
        self._dados = dados
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def json(self):
        if self._dados is None:
            raise ValueError("JSON inválido")
        return self._dados


class SessaoFalsa:
    def __init__(self, resposta=None, excecao=None):
        self.resposta = resposta
        self.excecao = excecao
        self.chamadas = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.chamadas.append({"url": url, "params": params, "headers": headers, "timeout": timeout})
        if self.excecao is not None:
            raise self.excecao
        return self.resposta


def criar_cliente(sessao, cache_segundos=0):
    return OpenFoodFactsClient(
        base_url="https://exemplo.org/",
        user_agent="Teste/1.0",
        timeout=5,
        cache_segundos=cache_segundos,
        session=sessao,
        pais=None,  # estes testes não tratam do filtro por país (ver tests/test_usda.py)
    )


def test_buscar_monta_a_chamada_e_ignora_itens_sem_codigo():
    sessao = SessaoFalsa(RespostaFalsa({
        "count": 2,
        "page": 1,
        "page_size": 12,
        "products": [PRODUTO_BRUTO, {"product_name": "Sem código"}],
    }))
    resultado = criar_cliente(sessao).buscar("aveia", pagina=1, tamanho=12)

    assert resultado["total"] == 2
    assert resultado["paginas"] == 1
    assert len(resultado["produtos"]) == 1
    assert resultado["produtos"][0]["nome"] == "Aveia em flocos"

    chamada = sessao.chamadas[0]
    assert chamada["url"] == "https://exemplo.org/cgi/search.pl"
    assert chamada["params"]["search_terms"] == "aveia"
    assert chamada["params"]["json"] == 1
    assert chamada["params"]["page_size"] == 12
    assert chamada["headers"]["User-Agent"] == "Teste/1.0"
    assert chamada["timeout"] == 5


def test_buscar_com_termo_vazio_nao_chama_a_api():
    sessao = SessaoFalsa(RespostaFalsa({}))
    resultado = criar_cliente(sessao).buscar("   ")

    assert resultado["produtos"] == []
    assert sessao.chamadas == []


def test_obter_produto_encontrado():
    sessao = SessaoFalsa(RespostaFalsa({"status": 1, "code": "7891000100103", "product": PRODUTO_BRUTO}))
    produto = criar_cliente(sessao).obter_produto("7891000100103")

    assert produto["codigo"] == "7891000100103"
    assert produto["nutriscore"] == "a"
    assert sessao.chamadas[0]["url"] == "https://exemplo.org/api/v2/product/7891000100103.json"
    assert "nutriments" in sessao.chamadas[0]["params"]["fields"]


def test_obter_produto_inexistente_retorna_none():
    sessao = SessaoFalsa(RespostaFalsa({"status": 0, "status_verbose": "product not found"}))
    assert criar_cliente(sessao).obter_produto("7891000100103") is None


def test_codigo_invalido_nem_chega_a_ser_consultado():
    sessao = SessaoFalsa(RespostaFalsa({}))
    assert criar_cliente(sessao).obter_produto("../../etc") is None
    assert sessao.chamadas == []


def test_timeout_vira_apierror():
    sessao = SessaoFalsa(excecao=requests.Timeout())
    with pytest.raises(ApiError, match="demorou"):
        criar_cliente(sessao).buscar("aveia")


def test_erro_de_conexao_vira_apierror():
    sessao = SessaoFalsa(excecao=requests.ConnectionError())
    with pytest.raises(ApiError, match="Não foi possível"):
        criar_cliente(sessao).buscar("aveia")


def test_erro_http_500_vira_apierror():
    sessao = SessaoFalsa(RespostaFalsa({}, status=500))
    with pytest.raises(ApiError):
        criar_cliente(sessao).buscar("aveia")


def test_limite_de_requisicoes_429_tem_mensagem_propria():
    sessao = SessaoFalsa(RespostaFalsa({}, status=429))
    with pytest.raises(ApiError, match="Muitas buscas"):
        criar_cliente(sessao).buscar("aveia")


def test_json_invalido_vira_apierror():
    sessao = SessaoFalsa(RespostaFalsa(dados=None))
    with pytest.raises(ApiError, match="inesperada"):
        criar_cliente(sessao).buscar("aveia")


def test_cache_evita_segunda_chamada_igual():
    sessao = SessaoFalsa(RespostaFalsa({"count": 0, "products": []}))
    cliente = criar_cliente(sessao, cache_segundos=600)
    cliente.buscar("aveia")
    cliente.buscar("aveia")

    assert len(sessao.chamadas) == 1


def test_normalizar_produto_formata_os_nutrientes():
    produto = normalizar_produto(PRODUTO_BRUTO)
    textos = {item["rotulo"]: item["texto"] for item in produto["nutrientes"]}

    assert textos["Valor energético"] == "389 kcal"
    assert textos["Carboidratos"] == "66,3 g"
    assert textos["Fibras"] == "10,6 g"
    assert textos["Sal"] == "0,01 g"
    assert produto["energia_100g"] == "389 kcal"


def test_normalizar_produto_sem_nutrientes_mostra_traco():
    produto = normalizar_produto({"code": "1234", "product_name": "Teste"})

    assert produto["nome"] == "Teste"
    assert produto["nutriscore"] == ""
    assert all(item["texto"] == "—" for item in produto["nutrientes"])
    assert produto["energia_100g"] == "—"


def test_normalizar_produto_ignora_nutriscore_invalido():
    produto = normalizar_produto({"code": "1234", "nutriscore_grade": "z"})
    assert produto["nutriscore"] == ""


def test_formatar_numero_usa_virgula():
    assert formatar_numero(12.5) == "12,5"
    assert formatar_numero(None) == "—"
    assert formatar_numero("abc") == "—"
    assert formatar_numero(0.1, 2, "g") == "0,10 g"
