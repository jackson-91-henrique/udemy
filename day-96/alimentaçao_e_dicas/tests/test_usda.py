"""Testes do cliente USDA, da lista de alimentos in natura e da busca do Open Food Facts por país.

Sem internet: a sessão HTTP é falsa.
"""
import pytest
import requests

from app.alimentos_naturais import alimentos_por_categoria, encontrar_alimento_natural
from app.api import ApiError, OpenFoodFactsClient, UsdaClient, normalizar_alimento_usda
from app.services.pdf_service import gerar_pdf_alimento
from tests.dados import PRODUTO_BRUTO
from tests.dados_usda import BANANA_USDA_BUSCA, BANANA_USDA_DETALHE


class RespostaFalsa:
    def __init__(self, dados=None, status=200):
        self._dados = dados
        self.status_code = status

    def json(self):
        if self._dados is None:
            raise ValueError("JSON inválido")
        return self._dados


class SessaoFalsa:
    def __init__(self, resposta):
        self.resposta = resposta
        self.chamadas = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.chamadas.append({"url": url, "params": params, "headers": headers, "timeout": timeout})
        return self.resposta


class SessaoSequencia:
    """Devolve uma resposta diferente a cada chamada, na ordem em que foram dadas."""

    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.chamadas = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.chamadas.append({"url": url, "params": params})
        return self.respostas.pop(0)


def criar_usda(sessao, api_key=None):
    return UsdaClient(
        base_url="https://exemplo.org/",
        api_key=api_key,
        timeout=5,
        cache_segundos=0,
        session=sessao,
    )


def textos_dos_nutrientes(produto):
    return {item["rotulo"]: item["texto"] for item in produto["nutrientes"]}


# ---------- Cliente USDA ----------

def test_buscar_usa_so_alimentos_in_natura_e_chave_padrao():
    sessao = SessaoFalsa(RespostaFalsa({"totalHits": 1, "currentPage": 1, "foods": [BANANA_USDA_BUSCA]}))
    resultado = criar_usda(sessao).buscar("banana raw", tamanho=8)

    chamada = sessao.chamadas[0]
    assert chamada["url"] == "https://exemplo.org/foods/search"
    assert chamada["params"]["query"] == "banana raw"
    assert chamada["params"]["dataType"] == "Foundation,SR Legacy"
    assert chamada["params"]["pageSize"] == 8
    assert chamada["params"]["api_key"] == "DEMO_KEY"
    assert resultado["total"] == 1
    assert resultado["produtos"][0]["nome"] == "Bananas, raw"


def test_chave_propria_substitui_a_padrao():
    sessao = SessaoFalsa(RespostaFalsa({"totalHits": 0, "foods": []}))
    criar_usda(sessao, api_key="minha-chave").buscar("banana raw")

    assert sessao.chamadas[0]["params"]["api_key"] == "minha-chave"


def test_obter_alimento_pelo_numero_fdc():
    sessao = SessaoFalsa(RespostaFalsa(BANANA_USDA_DETALHE))
    produto = criar_usda(sessao).obter_alimento(9000001)

    assert sessao.chamadas[0]["url"] == "https://exemplo.org/food/9000001"
    assert produto["codigo"] == "9000001"
    assert produto["energia_100g"] == "89 kcal"


def test_obter_alimento_nao_encontrado_retorna_none():
    sessao = SessaoFalsa(RespostaFalsa({}, status=404))
    assert criar_usda(sessao).obter_alimento(1) is None


def test_numero_fdc_invalido_nem_chega_a_ser_consultado():
    sessao = SessaoFalsa(RespostaFalsa({}))
    assert criar_usda(sessao).obter_alimento("../segredo") is None
    assert sessao.chamadas == []


def test_chave_recusada_mostra_aviso_da_chave():
    sessao = SessaoFalsa(RespostaFalsa({}, status=403))
    with pytest.raises(ApiError, match="USDA_API_KEY"):
        criar_usda(sessao).buscar("banana raw")


def test_limite_de_consultas_tem_mensagem_propria():
    sessao = SessaoFalsa(RespostaFalsa({}, status=429))
    with pytest.raises(ApiError, match="Limite de consultas da base USDA"):
        criar_usda(sessao).buscar("banana raw")


def test_erro_de_conexao_vira_apierror():
    class SessaoQueCai:
        def get(self, *args, **kwargs):
            raise requests.ConnectionError()

    with pytest.raises(ApiError, match="Não foi possível consultar"):
        criar_usda(SessaoQueCai()).buscar("banana raw")


# ---------- Normalização dos alimentos da USDA ----------

def test_normalizar_formato_da_busca():
    produto = normalizar_alimento_usda(BANANA_USDA_BUSCA)
    textos = textos_dos_nutrientes(produto)

    assert produto["fonte"] == "usda"
    assert produto["nutriscore"] == ""
    assert produto["imagem"] == ""
    assert textos["Valor energético"] == "89 kcal"
    assert textos["Carboidratos"] == "22,8 g"
    assert textos["Fibras"] == "2,6 g"


def test_normalizar_formato_do_detalhe_e_categoria_em_objeto():
    produto = normalizar_alimento_usda(BANANA_USDA_DETALHE)
    textos = textos_dos_nutrientes(produto)

    assert textos["Proteínas"] == "1,1 g"
    assert produto["categorias"] == "Fruits and Fruit Juices"


def test_sodio_em_miligramas_vira_sal_em_gramas():
    produto = normalizar_alimento_usda({
        "fdcId": 1,
        "description": "Teste",
        "foodNutrients": [{"nutrientNumber": "307", "unitName": "MG", "value": 500}],
    })
    assert textos_dos_nutrientes(produto)["Sal"] == "1,25 g"


def test_alimento_in_natura_gera_pdf_valido():
    produto = normalizar_alimento_usda(BANANA_USDA_DETALHE)
    assert gerar_pdf_alimento(produto).startswith(b"%PDF")


# ---------- Lista de alimentos in natura ----------

def test_encontra_alimento_pelo_nome_em_portugues():
    assert encontrar_alimento_natural("limão")["nome"] == "Limão-siciliano"
    assert encontrar_alimento_natural("Limao Taiti")["nome"] == "Limão-taiti"
    assert encontrar_alimento_natural("banana prata")["nome"] == "Banana"
    assert encontrar_alimento_natural("Maçã")["nome"] == "Maçã"


def test_nao_encontra_pedaco_de_palavra_nem_termo_vazio():
    assert encontrar_alimento_natural("bananada") is None
    assert encontrar_alimento_natural("xyz") is None
    assert encontrar_alimento_natural("") is None


def test_categorias_cobrem_todos_os_alimentos_da_lista():
    categorias = alimentos_por_categoria()
    total = sum(len(alimentos) for _categoria, alimentos in categorias)

    assert [categoria for categoria, _ in categorias][0] == "Frutas"
    assert total > 40
    assert all(alimentos for _categoria, alimentos in categorias)


# ---------- Open Food Facts: país e popularidade ----------

def test_busca_filtra_pelo_pais_e_ordena_por_popularidade():
    sessao = SessaoFalsa(RespostaFalsa({"count": 1, "products": [PRODUTO_BRUTO]}))
    cliente = OpenFoodFactsClient(
        base_url="https://exemplo.org/",
        user_agent="Teste/1.0",
        cache_segundos=0,
        session=sessao,
        pais="brazil",
    )
    resultado = cliente.buscar("aveia")

    params = sessao.chamadas[0]["params"]
    assert params["tagtype_0"] == "countries"
    assert params["tag_0"] == "brazil"
    assert params["sort_by"] == "unique_scans_n"
    assert resultado["fora_do_pais"] is False


def test_sem_produtos_no_pais_busca_no_mundo_e_avisa():
    sessao = SessaoSequencia([
        RespostaFalsa({"count": 0, "products": []}),
        RespostaFalsa({"count": 1, "products": [PRODUTO_BRUTO]}),
    ])
    cliente = OpenFoodFactsClient(
        base_url="https://exemplo.org/",
        user_agent="Teste/1.0",
        cache_segundos=0,
        session=sessao,
        pais="brazil",
    )
    resultado = cliente.buscar("aveia")

    assert sessao.chamadas[0]["params"]["tag_0"] == "brazil"
    assert "tag_0" not in sessao.chamadas[1]["params"]
    assert resultado["fora_do_pais"] is True
    assert resultado["total"] == 1


def test_sem_pais_configurado_a_busca_nao_filtra():
    sessao = SessaoFalsa(RespostaFalsa({"count": 0, "products": []}))
    cliente = OpenFoodFactsClient(
        base_url="https://exemplo.org/",
        user_agent="Teste/1.0",
        cache_segundos=0,
        session=sessao,
        pais=None,
    )
    cliente.buscar("aveia")

    assert "tag_0" not in sessao.chamadas[0]["params"]
