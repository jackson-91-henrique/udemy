"""Fábrica da aplicação (padrão 'application factory').

Use create_app() para criar a aplicação. Assim é fácil ter configurações
diferentes para desenvolvimento, testes e produção.
"""
import os
from datetime import datetime

from flask import Flask, jsonify, render_template, request
from flask_wtf.csrf import CSRFError

from .config import INSTANCE_DIR, STATIC_DIR, TEMPLATE_DIR, Config
from .extensions import csrf, db, login_manager
from .models import STATUS, TIPOS
from .services import obter_favoritos_ids
from .utils import (
    formatar_moeda,
    formatar_telefone,
    link_mapa,
    link_whatsapp,
    sim_nao,
)


def create_app(config_class=Config):
    app = Flask(
        __name__,
        instance_path=INSTANCE_DIR,
        template_folder=TEMPLATE_DIR,
        static_folder=STATIC_DIR,
        static_url_path="/static",
    )
    app.config.from_object(config_class)

    for pasta in (app.instance_path, app.config["PASTA_FOTOS_CASAS"], app.config["PASTA_FOTOS_PERFIS"]):
        os.makedirs(pasta, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Blueprints (cada um cuida de uma parte do site)
    from web.auth import bp as bp_auth
    from web.main import bp as bp_principal
    from web.painel import bp as bp_painel
    from api.routes import bp as bp_api

    app.register_blueprint(bp_principal)
    app.register_blueprint(bp_auth)
    app.register_blueprint(bp_painel)
    app.register_blueprint(bp_api)

    # Filtros e variáveis disponíveis nos templates
    app.jinja_env.filters.update(moeda=formatar_moeda, telefone=formatar_telefone, sim_nao=sim_nao)
    app.jinja_env.globals.update(
        STATUS=STATUS,
        TIPOS=TIPOS,
        favoritos_ids=obter_favoritos_ids,
        link_whatsapp=link_whatsapp,
        link_mapa=link_mapa,
        ano_atual=datetime.now().year,
    )

    _registrar_erros(app)
    _cabecalhos_seguranca(app)

    with app.app_context():
        db.create_all()

    return app


def _registrar_erros(app):
    def resposta_erro(codigo, titulo, mensagem):
        if request.path.startswith("/api/"):
            return jsonify(erro=titulo, mensagem=mensagem), codigo
        return render_template("erros/erro.html", codigo=codigo, titulo=titulo, mensagem=mensagem), codigo

    @app.errorhandler(400)
    def erro_400(erro):
        return resposta_erro(400, "Requisição inválida", "Não foi possível processar o pedido.")

    @app.errorhandler(403)
    def erro_403(erro):
        return resposta_erro(403, "Acesso negado", "Você não tem permissão para acessar esta página.")

    @app.errorhandler(404)
    def erro_404(erro):
        return resposta_erro(404, "Página não encontrada", "O endereço que você procurou não existe ou foi removido.")

    @app.errorhandler(413)
    def erro_413(erro):
        return resposta_erro(413, "Arquivos grandes demais", "O envio ultrapassou o limite. Envie fotos menores.")

    @app.errorhandler(CSRFError)
    def erro_csrf(erro):
        return resposta_erro(400, "Sessão expirada", "Sua sessão expirou. Recarregue a página e tente de novo.")

    @app.errorhandler(500)
    def erro_500(erro):
        db.session.rollback()
        return resposta_erro(500, "Algo deu errado", "Ocorreu um erro inesperado. Tente novamente em instantes.")


def _cabecalhos_seguranca(app):
    @app.after_request
    def adicionar_cabecalhos(resposta):
        resposta.headers.setdefault("X-Content-Type-Options", "nosniff")
        resposta.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resposta.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return resposta
