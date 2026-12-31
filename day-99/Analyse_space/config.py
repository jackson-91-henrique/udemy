import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
CAMINHO_BANCO = os.path.join(INSTANCE_DIR, "analyse_space.db")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "troque-esta-chave-em-producao")
    # No Windows o SQLite aceita barras normais: sqlite:///C:/pasta/arquivo.db
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + CAMINHO_BANCO.replace("\\", "/")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CAMINHO_LANCAMENTOS = os.path.join(BASE_DIR, "app", "data", "lancamentos.csv")
