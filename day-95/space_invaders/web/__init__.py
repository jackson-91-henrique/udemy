"""Blueprint das páginas HTML."""
from flask import Blueprint, render_template

web_bp = Blueprint("web", __name__)


@web_bp.get("/")
def index():
    return render_template("index.html", title="Space Invaders")
