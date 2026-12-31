import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY_PADRAO = "troque-esta-chave-em-producao"


def _carregar_env() -> None:
    """Lê o arquivo .env aceitando UTF-8 com ou sem BOM e, se preciso, ANSI (cp1252).

    O Bloco de Notas do Windows pode salvar com BOM. Sem 'utf-8-sig', a primeira
    chave vira '\\ufeffSECRET_KEY' e é ignorada sem nenhum aviso.
    """
    caminho = BASE_DIR / ".env"
    if not caminho.exists():
        return
    try:
        load_dotenv(caminho, encoding="utf-8-sig")
    except UnicodeDecodeError:
        load_dotenv(caminho, encoding="cp1252")


_carregar_env()


class Config:
    """Configurações padrão. As chaves sensíveis ficam no arquivo .env."""

    SITE_NAME = "Mostruário Moderno"
    # Endereço público do site, por exemplo https://loja.exemplo.com. Obrigatório em produção.
    SITE_URL = os.environ.get("SITE_URL", "").strip().rstrip("/")
    # desenvolvimento (padrão) ou producao. Em producao o site exige SECRET_KEY própria
    # e liga o cookie seguro (somente HTTPS).
    APP_ENV = os.environ.get("APP_ENV", "desenvolvimento").strip().lower()
    SECRET_KEY = os.environ.get("SECRET_KEY", SECRET_KEY_PADRAO)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False
    WTF_CSRF_ENABLED = True
    MAX_QUANTITY = 10
    CURRENCY = "brl"
    AUTO_INIT_DB = True
    # 1 cria as ilustrações de exemplo. Vazio = automático (ligado fora de produção, desligado em producao).
    CARREGAR_CATALOGO_DEMO = os.environ.get("CARREGAR_CATALOGO_DEMO", "")
    # Fuso usado para mostrar datas ao cliente. O banco guarda em UTC.
    FUSO_HORARIO = os.environ.get("FUSO_HORARIO", "").strip() or "America/Sao_Paulo"
    # Tempo até a página de pagamento do Stripe expirar (o Stripe aceita de 30 min a 24 h).
    PAYMENT_EXPIRA_MINUTOS = 60

    STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY", "")
    STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "")
