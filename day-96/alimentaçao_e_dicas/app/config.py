"""Configurações do projeto.

Os valores podem vir do arquivo .env (na raiz do projeto) ou de variáveis de ambiente.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _env(nome, padrao=None):
    """Lê uma variável de ambiente; string vazia conta como não definida."""
    valor = os.environ.get(nome)
    return valor if valor not in (None, "") else padrao


def _verdadeiro(valor, padrao=False):
    if valor is None:
        return padrao
    return valor.strip().lower() in {"1", "true", "sim", "yes", "on"}


class Config:
    """Configuração padrão."""

    SECRET_KEY = _env("SECRET_KEY", "troque-esta-chave-em-producao")

    # Open Food Facts: produtos industrializados (gratuita e sem chave)
    OFF_BASE_URL = _env("OFF_BASE_URL", "https://world.openfoodfacts.org")
    OFF_TIMEOUT = float(_env("OFF_TIMEOUT", "10"))
    OFF_USER_AGENT = _env("OFF_USER_AGENT", "AlimentacaoEDicas/1.0 (projeto de estudo)")
    OFF_CACHE_SEGUNDOS = int(_env("OFF_CACHE_SEGUNDOS", "600"))
    # Mostra primeiro os produtos vendidos neste país (nome em inglês, como "brazil" ou "portugal")
    OFF_PAIS = _env("OFF_PAIS", "brazil")

    # USDA FoodData Central: alimentos in natura, como frutas e legumes
    USDA_BASE_URL = _env("USDA_BASE_URL", "https://api.nal.usda.gov/fdc/v1")
    USDA_API_KEY = _env("USDA_API_KEY", "DEMO_KEY")
    USDA_TIMEOUT = float(_env("USDA_TIMEOUT", "10"))

    # Fotos livres (Wikimedia Commons): guardadas em memória por 7 dias
    FOTOS_CACHE_SEGUNDOS = int(_env("FOTOS_CACHE_SEGUNDOS", "604800"))

    RESULTADOS_POR_PAGINA = 12
    RESULTADOS_NATURAIS = 8

    # Envio de e-mail (SMTP)
    MAIL_SERVER = _env("MAIL_SERVER")
    MAIL_PORT = int(_env("MAIL_PORT", "587"))
    MAIL_USE_TLS = _verdadeiro(_env("MAIL_USE_TLS"), True)
    MAIL_USERNAME = _env("MAIL_USERNAME")
    MAIL_PASSWORD = _env("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = _env("MAIL_DEFAULT_SENDER")
