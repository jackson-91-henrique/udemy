import os

from flask import Flask, g, session

from .config import BASE_DIR, Config
from .db import close_db, get_db, init_db


def create_app(extra_config=None):
    app = Flask(
        __name__,
        instance_path=os.path.join(BASE_DIR, "instance"),
        template_folder=os.path.join(BASE_DIR, "template"),
        static_folder=os.path.join(BASE_DIR, "static"),
    )
    app.config.from_object(Config)
    if extra_config:
        app.config.update(extra_config)

    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()

    from api import bp as api_bp
    from web import bp as web_bp

    app.register_blueprint(api_bp)
    app.register_blueprint(web_bp)

    @app.before_request
    def carregar_usuario():
        uid = session.get("usuario_id")
        g.usuario = None
        if uid:
            g.usuario = get_db().execute(
                "SELECT id, nome, email FROM usuarios WHERE id = ?", (uid,)
            ).fetchone()

    return app
