"""Fábrica da aplicação Flask (create_app).

O run.py e os testes chamam create_app(). Caminhos de templates e de arquivos
estáticos são definidos explicitamente para funcionar em qualquer pasta de execução.
"""

import os

from flask import Flask, jsonify, render_template, request

from app.extensions import db
from app.formatacao import (formatar_data, formatar_kg, formatar_metros,
                            formatar_milhoes, formatar_numero, formatar_percentual)
from config import BASE_DIR, INSTANCE_DIR, Config


def create_app(configuracoes=None):
    app = Flask(
        __name__,
        instance_path=INSTANCE_DIR,
        static_folder=os.path.join(BASE_DIR, "static"),
        template_folder=os.path.join(BASE_DIR, "templates"),
    )
    app.config.from_object(Config)
    if configuracoes:
        app.config.update(configuracoes)

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    app.jinja_env.filters["numero"] = formatar_numero
    app.jinja_env.filters["percentual"] = formatar_percentual
    app.jinja_env.filters["data"] = formatar_data
    app.jinja_env.filters["milhoes"] = formatar_milhoes
    app.jinja_env.filters["kg"] = formatar_kg
    app.jinja_env.filters["metros"] = formatar_metros

    from api.routes import api_bp
    from web.routes import web_bp

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    from app import models  # noqa: F401  (registra as tabelas antes de criá-las)
    from app.seed import garantir_dados_iniciais

    with app.app_context():
        db.create_all()
        garantir_dados_iniciais(app.config["CAMINHO_LANCAMENTOS"])

    @app.errorhandler(404)
    def nao_encontrado(erro):
        if request.path.startswith("/api/"):
            return jsonify({"erro": "Recurso não encontrado."}), 404
        mensagem = "Não encontramos a página que você procurou."
        return render_template("erro.html", codigo=404, mensagem=mensagem), 404

    return app
