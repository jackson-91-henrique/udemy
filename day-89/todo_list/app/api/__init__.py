"""Blueprint da API JSON, disponível em /api."""
from flask import Blueprint

api_bp = Blueprint("api", __name__, url_prefix="/api")

from app.api import routes  # noqa: E402,F401  (registra as rotas no blueprint)
