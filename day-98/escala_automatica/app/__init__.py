"""Fábrica da aplicação Flask (application factory)."""
import os

from flask import Flask

from app.config import BASE_DIR, INSTANCE_DIR, Config
from app.extensions import db


def create_app(test_config=None, seed=True):
    app = Flask(
        __name__,
        instance_path=INSTANCE_DIR,
        instance_relative_config=True,
        template_folder=os.path.join(BASE_DIR, "templates"),
        static_folder=os.path.join(BASE_DIR, "static"),
    )
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)

    from api import api_bp
    from web import web_bp

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    with app.app_context():
        from app import models  # noqa: F401  (registra as tabelas)
        db.create_all()
        if seed and models.Medico.query.first() is None:
            from app.seed import popular_banco
            popular_banco()

    return app
