"""Fábrica da aplicação Flask do Rex Automatizado."""
from flask import Flask, jsonify, render_template, request

from .bot.controlador import ControladorBot
from .bot.tela import ativar_dpi
from .config import INSTANCE_DIR, STATIC_DIR, TEMPLATE_DIR, Config
from .db import iniciar_banco


def create_app() -> Flask:
    ativar_dpi()
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    app = Flask(
        __name__,
        template_folder=str(TEMPLATE_DIR),
        static_folder=str(STATIC_DIR),
        static_url_path="/static",
        instance_path=str(INSTANCE_DIR),
    )
    app.config.from_object(Config)
    iniciar_banco()
    app.extensions["bot"] = ControladorBot()

    from .api import bp as api_bp
    from .web import bp as web_bp

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    @app.errorhandler(404)
    def nao_encontrado(_erro):
        if request.path.startswith("/api/"):
            return jsonify({"erro": "Rota não encontrada."}), 404
        return render_template("404.html"), 404

    return app
