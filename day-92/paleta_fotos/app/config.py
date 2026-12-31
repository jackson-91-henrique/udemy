import os

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "mude-esta-chave-em-producao")
    DATABASE = os.path.join(BASE_DIR, "instance", "paleta_fotos.sqlite")
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "fotos")
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "bmp"}
    # Limite técnico só para a tela e o banco não ficarem pesados. Não é o número de cores extraídas.
    MAX_CORES = 200
