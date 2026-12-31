"""Fixtures compartilhadas pelos testes.

Nenhum teste acessa a internet: os clientes das APIs e o serviço de fotos são substituídos por versões falsas.
"""
import pytest

from app import create_app
from app.api import normalizar_alimento_usda, normalizar_produto
from app.config import Config
from tests.dados import PRODUTO_BRUTO
from tests.dados_usda import BANANA_USDA_BUSCA, BANANA_USDA_DETALHE


class ConfigTeste(Config):
    TESTING = True
    SECRET_KEY = "chave-de-teste"
    OFF_CACHE_SEGUNDOS = 0
    MAIL_SERVER = None
    MAIL_USERNAME = None
    MAIL_PASSWORD = None
    MAIL_DEFAULT_SENDER = None


class ConfigComEmail(ConfigTeste):
    MAIL_SERVER = "smtp.exemplo.com"
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = "usuario"
    MAIL_PASSWORD = "senha"
    MAIL_DEFAULT_SENDER = "nao-responda@exemplo.com"


class ClienteFalso:
    """Imita o OpenFoodFactsClient sem fazer chamadas de rede."""

    def __init__(self):
        self.erro = None
        self.total = 1
        self.paginas = 1
        self.buscas = []

    def buscar(self, termo, pagina=1, tamanho=12):
        if self.erro is not None:
            raise self.erro
        self.buscas.append((termo, pagina, tamanho))
        return {
            "total": self.total,
            "pagina": pagina,
            "paginas": self.paginas,
            "produtos": [normalizar_produto(PRODUTO_BRUTO)],
            "fora_do_pais": False,
        }

    def obter_produto(self, codigo):
        if self.erro is not None:
            raise self.erro
        if codigo != PRODUTO_BRUTO["code"]:
            return None
        return normalizar_produto(PRODUTO_BRUTO)


class ClienteUsdaFalso:
    """Imita o UsdaClient sem fazer chamadas de rede."""

    def __init__(self):
        self.erro = None
        self.buscas = []

    def buscar(self, consulta, pagina=1, tamanho=8):
        if self.erro is not None:
            raise self.erro
        self.buscas.append((consulta, pagina, tamanho))
        return {
            "total": 1,
            "pagina": pagina,
            "paginas": 1,
            "produtos": [normalizar_alimento_usda(BANANA_USDA_BUSCA)],
        }

    def obter_alimento(self, fdc_id):
        if self.erro is not None:
            raise self.erro
        if str(fdc_id) != str(BANANA_USDA_DETALHE["fdcId"]):
            return None
        return normalizar_alimento_usda(BANANA_USDA_DETALHE)


class ClienteFotosFalso:
    """Imita o FotoService: devolve a foto que o teste definir (ou nenhuma)."""

    def __init__(self):
        self.resultado = None
        self.buscas = []

    def buscar_foto(self, termo):
        self.buscas.append(termo)
        return self.resultado


@pytest.fixture
def cliente():
    return ClienteFalso()


@pytest.fixture
def usda():
    return ClienteUsdaFalso()


@pytest.fixture
def fotos():
    return ClienteFotosFalso()


@pytest.fixture
def app(cliente, usda, fotos):
    return create_app(ConfigTeste, cliente=cliente, usda=usda, fotos=fotos)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def app_com_email(cliente, usda, fotos):
    return create_app(ConfigComEmail, cliente=cliente, usda=usda, fotos=fotos)


@pytest.fixture
def client_com_email(app_com_email):
    return app_com_email.test_client()
