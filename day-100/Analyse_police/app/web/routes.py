"""Páginas HTML: início e análise."""
from __future__ import annotations

from flask import Blueprint, current_app, render_template

from ..services import analise
from ..services.dados import carregar_dados

bp = Blueprint("web", __name__)


def _dados():
    return carregar_dados(str(current_app.config["DATA_DIR"]))


@bp.get("/")
def index():
    return render_template("index.html", d=analise.destaques(_dados()))


@bp.get("/analise", endpoint="analise")
def pagina_analise():
    return render_template("analise.html", d=analise.destaques(_dados()))
