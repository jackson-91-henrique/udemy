"""Blueprint das páginas HTML (início, lista, cadastro, entrada e saída)."""
from flask import Blueprint

web_bp = Blueprint("web", __name__)

from app.web import routes  # noqa: E402,F401  (registra as rotas no blueprint)
