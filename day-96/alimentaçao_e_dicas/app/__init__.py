"""Fábrica da aplicação: cria e configura o Flask."""
from datetime import date

from flask import Flask, render_template

from app.api import EXTENSAO_CLIENTE, EXTENSAO_USDA, OpenFoodFactsClient, UsdaClient
from app.config import BASE_DIR, Config
from app.fotos import EXTENSAO_FOTOS, FotoService
from app.web.routes import bp as web_bp


def create_app(config_class=Config, cliente=None, usda=None, fotos=None):
    """Cria e configura a aplicação.

    Os parâmetros `cliente` (Open Food Facts), `usda` e `fotos` permitem trocar as
    conexões reais por clientes falsos nos testes.
    """
    app = Flask(
        __name__,
        instance_path=str(BASE_DIR / "instance"),
        instance_relative_config=True,
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static"),
    )
    app.config.from_object(config_class)
    # Opcional: se existir instance/config.py, ele sobrescreve as configurações.
    app.config.from_pyfile("config.py", silent=True)

    if cliente is None:
        cliente = OpenFoodFactsClient(
            base_url=app.config["OFF_BASE_URL"],
            user_agent=app.config["OFF_USER_AGENT"],
            timeout=app.config["OFF_TIMEOUT"],
            cache_segundos=app.config["OFF_CACHE_SEGUNDOS"],
            pais=app.config["OFF_PAIS"],
        )
    if usda is None:
        usda = UsdaClient(
            base_url=app.config["USDA_BASE_URL"],
            api_key=app.config["USDA_API_KEY"],
            timeout=app.config["USDA_TIMEOUT"],
            cache_segundos=app.config["OFF_CACHE_SEGUNDOS"],
        )
    if fotos is None:
        fotos = FotoService(cache_segundos=app.config["FOTOS_CACHE_SEGUNDOS"])
    app.extensions[EXTENSAO_CLIENTE] = cliente
    app.extensions[EXTENSAO_USDA] = usda
    app.extensions[EXTENSAO_FOTOS] = fotos

    app.register_blueprint(web_bp)

    @app.context_processor
    def variaveis_globais():
        return {"ano_atual": date.today().year}

    @app.errorhandler(404)
    def pagina_nao_encontrada(erro):
        return (
            render_template(
                "erro.html",
                titulo="Página não encontrada",
                mensagem="O endereço que você acessou não existe ou foi movido.",
            ),
            404,
        )

    return app
