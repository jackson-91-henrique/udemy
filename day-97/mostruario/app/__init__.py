import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from flask import Flask, jsonify, render_template, request

from .cart import cart_count
from .config import SECRET_KEY_PADRAO, Config
from .extensions import csrf, db, login_manager
from .payments import CARTOES_TESTE, modo_stripe, stripe_configured
from .utils import format_brl, formatar_datahora


def create_app(test_config=None):
    """Fábrica da aplicação: configura banco, login, CSRF, blueprints e dados iniciais."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    if app.config.get("APP_ENV") == "producao":
        if app.config["SECRET_KEY"] == SECRET_KEY_PADRAO:
            raise RuntimeError("Em producao, defina uma SECRET_KEY propria no arquivo .env.")
        if not (app.config.get("SITE_URL") or "").startswith("https://"):
            raise RuntimeError(
                "Em producao, defina SITE_URL com o endereco publico em HTTPS, "
                "por exemplo SITE_URL=https://loja.exemplo.com"
            )
        app.config["SESSION_COOKIE_SECURE"] = True

    try:
        ZoneInfo(app.config["FUSO_HORARIO"])
    except Exception:
        raise RuntimeError(
            f"FUSO_HORARIO inválido: {app.config['FUSO_HORARIO']}. Use um nome como America/Sao_Paulo. "
            "Se o nome estiver certo, falta o pacote tzdata: rode python -m pip install -r requirements.txt"
        )

    os.makedirs(app.instance_path, exist_ok=True)
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        caminho_banco = Path(app.instance_path) / "mostruario.db"
        app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{caminho_banco.as_posix()}"

    app.json.ensure_ascii = False

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from . import models  # noqa: F401  registra os modelos e o carregador de usuário
    from .api import api_bp
    from .web import web_bp

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp, url_prefix="/api")
    app.jinja_env.filters["brl"] = format_brl
    app.jinja_env.filters["datahora"] = lambda valor: formatar_datahora(valor, app.config["FUSO_HORARIO"])

    @app.context_processor
    def variaveis_globais():
        return {
            "site_name": app.config["SITE_NAME"],
            "cart_count": cart_count(),
            "stripe_ativo": stripe_configured(),
            "stripe_modo": modo_stripe(),
            "cartoes_teste": CARTOES_TESTE,
            "current_year": datetime.now(ZoneInfo(app.config["FUSO_HORARIO"])).year,
        }

    @app.errorhandler(404)
    def nao_encontrado(_erro):
        if request.path.startswith("/api/"):
            return jsonify(erro="Recurso não encontrado."), 404
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def erro_interno(_erro):
        db.session.rollback()
        if request.path.startswith("/api/"):
            return jsonify(erro="Erro interno do servidor."), 500
        return render_template("500.html"), 500

    with app.app_context():
        db.create_all()
        demo = app.config.get("CARREGAR_CATALOGO_DEMO")
        if demo in (None, ""):
            demo_ativo = app.config["APP_ENV"] != "producao"
        elif isinstance(demo, bool):
            demo_ativo = demo
        else:
            demo_ativo = str(demo).strip() == "1"
        if app.config.get("AUTO_INIT_DB") and demo_ativo:
            from .seed import popular_banco_se_vazio

            popular_banco_se_vazio()

        # Registra no terminal os problemas de configuração (chave no lugar errado,
        # segredo do webhook ausente, chave real em desenvolvimento etc.).
        from .diagnostico import ERRO, AVISO, diagnosticar

        valores = {
            chave: app.config.get(chave) or ""
            for chave in ("APP_ENV", "SECRET_KEY", "STRIPE_SECRET_KEY", "STRIPE_WEBHOOK_SECRET", "SITE_URL")
        }
        for achado in diagnosticar(valores):
            if achado.nivel == ERRO:
                app.logger.error("Configuracao - %s: %s", achado.assunto, achado.detalhe)
            elif achado.nivel == AVISO:
                app.logger.warning("Configuracao - %s: %s", achado.assunto, achado.detalhe)

    return app
