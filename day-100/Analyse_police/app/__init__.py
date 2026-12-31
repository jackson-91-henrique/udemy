"""Fábrica da aplicação Flask (padrão 'application factory')."""
from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify, render_template, request

from .api import api_bp
from .config import BASE_DIR, Config
from .services.formato import numero, percentual
from .web import web_bp


def create_app(config_extra: dict | None = None) -> Flask:
    app = Flask(
        __name__,
        instance_path=str(BASE_DIR / "instance"),
        instance_relative_config=True,
    )
    app.config.from_object(Config)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.config.from_pyfile("config.py", silent=True)  # opcional: instance/config.py
    if config_extra:
        app.config.update(config_extra)

    app.jinja_env.filters.update(numero=numero, percentual=percentual)
    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    @app.errorhandler(404)
    def nao_encontrado(erro):
        if request.path.startswith("/api/"):
            return jsonify({"erro": "Rota não encontrada", "caminho": request.path}), 404
        return render_template("erro.html", codigo=404, mensagem="Página não encontrada."), 404

    return app
