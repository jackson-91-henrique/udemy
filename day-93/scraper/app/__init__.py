"""Fábrica da aplicação Flask (padrão application factory)."""
from __future__ import annotations

from flask import Flask, jsonify, render_template, request

from config import INSTANCE_DIR, STATIC_DIR, TEMPLATE_DIR, Config


def create_app(config_extra: dict | None = None) -> Flask:
    # Pastas definidas explicitamente: o projeto usa static/ e template/ na raiz,
    # e não dentro do pacote app/ (que é o padrão do Flask).
    app = Flask(
        __name__,
        instance_path=str(INSTANCE_DIR),
        static_folder=str(STATIC_DIR),
        static_url_path="/static",
        template_folder=str(TEMPLATE_DIR),
    )
    app.config.from_object(Config)
    if config_extra:
        app.config.update(config_extra)

    # Importações feitas aqui dentro evitam importações circulares.
    from api import api_bp
    from app.utils import formatar_decimal
    from web import web_bp

    app.add_template_filter(formatar_decimal, "decimal")
    app.register_blueprint(api_bp)
    app.register_blueprint(web_bp)

    @app.errorhandler(404)
    def pagina_nao_encontrada(_erro):
        if request.path.startswith("/api/"):
            return jsonify(erro="Recurso não encontrado."), 404
        return render_template("404.html"), 404

    return app
