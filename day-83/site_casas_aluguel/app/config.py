"""Configurações do projeto 'Alugue Sua Casa'.

Tudo que muda entre ambientes (desenvolvimento, testes e produção) fica aqui.
Valores sensíveis, como a SECRET_KEY, podem vir de variáveis de ambiente.
"""
import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATE_DIR = os.path.join(BASE_DIR, "template")


def caminho_sqlite(caminho):
    """Monta a URL do SQLite aceitando caminhos do Windows (C:\\...)."""
    return "sqlite:///" + caminho.replace("\\", "/")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "troque-esta-chave-em-producao")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", caminho_sqlite(os.path.join(INSTANCE_DIR, "alugue.db"))
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Uploads de imagens
    MAX_CONTENT_LENGTH = 55 * 1024 * 1024  # total por requisição (10 fotos de 5 MB)
    MAX_FOTO_BYTES = 5 * 1024 * 1024       # limite por foto
    MAX_FOTOS_POR_CASA = 10
    EXTENSOES_IMAGEM = {"png", "jpg", "jpeg", "webp"}
    PASTA_FOTOS = os.path.join(STATIC_DIR, "fotos")
    PASTA_FOTOS_CASAS = os.path.join(PASTA_FOTOS, "casas")
    PASTA_FOTOS_PERFIS = os.path.join(PASTA_FOTOS, "perfis")

    # Listagens
    ITENS_POR_PAGINA = 9

    # Sessão e cookies
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_DURATION = timedelta(days=30)


class ConfigTeste(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite://"
