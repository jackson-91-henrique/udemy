"""Caminhos e configurações do projeto."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"
TEMPLATE_DIR = BASE_DIR / "template"
STATIC_DIR = BASE_DIR / "static"
DB_PATH = INSTANCE_DIR / "rex.db"
CALIBRACAO_PATH = INSTANCE_DIR / "calibracao.json"


class Config:
    SECRET_KEY = "rex-automatizado-troque-em-producao"
    # Jogo embutido na página Jogar. Para trocar de versão, mude só esta linha.
    JOGO_URL = "https://elgoog.im/t-rex/"
    # Segundos de contagem antes de o bot começar a jogar
    CONTAGEM_REGRESSIVA = 3
