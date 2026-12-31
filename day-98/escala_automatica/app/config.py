import os

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
CAMINHO_BANCO = os.path.join(INSTANCE_DIR, "escala.db").replace("\\", "/")


class Config:
    SECRET_KEY = os.environ.get("ESCALA_SECRET_KEY", "troque-esta-chave-em-producao")
    SQLALCHEMY_DATABASE_URI = os.environ.get("ESCALA_DATABASE_URL", f"sqlite:///{CAMINHO_BANCO}")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
