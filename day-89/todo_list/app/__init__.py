"""Fábrica da aplicação Todo List (padrão application factory)."""
import mimetypes
import os
from datetime import datetime

import flask_wtf.csrf as protecao_csrf
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from werkzeug.exceptions import HTTPException

from app.cli import registrar_comandos
from app.config import BASE_DIR, INSTANCE_DIR, configuracoes
from app.extensions import csrf, db, login_manager
from app.migracoes import aplicar_migracoes

MENSAGENS_HTTP = {
    400: "Requisição inválida.",
    401: "Você precisa entrar na sua conta para continuar.",
    403: "Acesso negado.",
    404: "Não encontramos a página que você procurava.",
    405: "Método não permitido.",
    500: "Ocorreu um erro inesperado. Tente novamente em instantes.",
}


def create_app(nome_configuracao: str | None = None, config_extra: dict | None = None) -> Flask:
    # Tipos MIME explícitos: evitam que o Windows sirva JavaScript e SVG como texto simples.
    mimetypes.add_type("application/javascript", ".js")
    mimetypes.add_type("image/svg+xml", ".svg")

    nome = nome_configuracao or os.environ.get("FLASK_CONFIG", "development")
    app = Flask(
        __name__,
        instance_path=str(INSTANCE_DIR),
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static"),
    )
    app.config.from_object(configuracoes[nome])
    if config_extra:
        app.config.update(config_extra)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)

    from app import models  # noqa: F401  (registra as tabelas e o carregador de usuário)
    from app.api import api_bp
    from app.web import web_bp

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp)

    with app.app_context():
        db.create_all()
        # Adiciona colunas novas em bancos antigos, sem apagar as listas já salvas.
        for alteracao in aplicar_migracoes():
            app.logger.info("Banco de dados atualizado: %s (listas existentes foram mantidas)", alteracao)

    registrar_comandos(app)
    _registrar_tratadores(app)
    _registrar_cabecalhos(app)
    return app


def _registrar_tratadores(app: Flask) -> None:
    @login_manager.unauthorized_handler
    def nao_autorizado():
        if request.path.startswith("/api/"):
            return jsonify(erro=MENSAGENS_HTTP[401]), 401
        flash("Entre na sua conta para acessar esta página.", "info")
        return redirect(url_for("web.entrar"))

    @app.errorhandler(protecao_csrf.CSRFError)
    def erro_csrf(erro):
        app.logger.info("Requisição recusada pela proteção CSRF: %s", erro.description)
        if request.path.startswith("/api/"):
            return jsonify(erro="Sua sessão expirou. Recarregue a página e tente novamente."), 400
        flash("Sua sessão expirou. Envie o formulário novamente.", "error")
        return redirect(url_for("web.index"))

    @app.errorhandler(HTTPException)
    def erro_http(erro: HTTPException):
        codigo = erro.code or 500
        if codigo >= 500:
            db.session.rollback()
        mensagem = MENSAGENS_HTTP.get(codigo, erro.description or "Algo deu errado.")
        if request.path.startswith("/api/"):
            return jsonify(erro=mensagem), codigo
        return render_template("erros/erro.html", codigo=codigo, mensagem=mensagem), codigo

    @app.context_processor
    def variaveis_globais():
        return {"ano_atual": datetime.now().year}


def _registrar_cabecalhos(app: Flask) -> None:
    @app.after_request
    def cabecalhos_de_seguranca(resposta):
        resposta.headers.setdefault("X-Content-Type-Options", "nosniff")
        resposta.headers.setdefault("X-Frame-Options", "DENY")
        resposta.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resposta.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; "
            "base-uri 'self'; form-action 'self'",
        )
        return resposta
