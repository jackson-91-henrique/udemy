"""Rotas das páginas HTML."""
from flask import Blueprint, current_app, redirect, render_template, url_for

from app import tts_service

web_bp = Blueprint("web", __name__)


@web_bp.get("/")
def index():
    config = current_app.config
    return render_template(
        "index.html",
        voices=tts_service.list_voices(config),
        max_mb=config["MAX_UPLOAD_MB"],
        speed_min=config["SPEED_MIN"],
        speed_max=config["SPEED_MAX"],
        volume_min=config["VOLUME_MIN"],
        volume_max=config["VOLUME_MAX"],
    )


@web_bp.get("/favicon.ico")
def favicon():
    return redirect(url_for("static", filename="favicon/favicon.svg"))
