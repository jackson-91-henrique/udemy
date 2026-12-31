"""Fábrica da aplicação Flask (Application Factory)."""
from pathlib import Path

from flask import Flask

from app.db import init_app as init_database

ROOT_DIR = Path(__file__).resolve().parent.parent


def create_app(test_config=None):
    app = Flask(
        __name__,
        instance_path=str(ROOT_DIR / "instance"),
        static_folder=str(ROOT_DIR / "static"),
        template_folder=str(ROOT_DIR / "templates"),
    )
    app.config.from_mapping(
        SECRET_KEY="troque-esta-chave-em-producao",
        DATABASE=str(ROOT_DIR / "instance" / "space_invaders.sqlite"),
    )
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    init_database(app)

    from api import api_bp
    from web import web_bp

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp, url_prefix="/api")
    return app
