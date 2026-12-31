"""Fábrica da aplicação Flask: registra páginas, API, banco e pastas de trabalho."""
import logging
from pathlib import Path

from flask import Flask, jsonify, request
from werkzeug.exceptions import NotFound, RequestEntityTooLarge

from app import database
from config import Config

ROOT_DIR = Path(__file__).resolve().parent.parent


def create_app(config_class=Config) -> Flask:
    app = Flask(
        __name__,
        template_folder=str(ROOT_DIR / "template"),
        static_folder=str(ROOT_DIR / "static"),
    )
    app.config.from_object(config_class)

    for folder in (app.config["UPLOAD_DIR"], app.config["AUDIO_DIR"]):
        Path(folder).mkdir(parents=True, exist_ok=True)
    database.init_db(app.config["DATABASE_PATH"])

    # Importados aqui para evitar importação circular entre pacotes.
    from api import api_bp
    from web import web_bp

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp, url_prefix="/api/v1")

    @app.errorhandler(RequestEntityTooLarge)
    def file_too_large(_error):
        limit = app.config["MAX_UPLOAD_MB"]
        return jsonify(error=f"O arquivo passa do limite de {limit} MB."), 413

    @app.errorhandler(NotFound)
    def not_found(error):
        if request.path.startswith("/api/"):
            return jsonify(error="Rota não encontrada."), 404
        return error.get_response()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    return app
