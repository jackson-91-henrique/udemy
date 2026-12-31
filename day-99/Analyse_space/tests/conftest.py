import pytest

from app import create_app


@pytest.fixture(scope="session")
def app(tmp_path_factory):
    """App de teste com um banco SQLite temporário. Carregado uma vez por sessão."""
    caminho_banco = tmp_path_factory.mktemp("banco") / "teste.db"
    aplicacao = create_app({
        "TESTING": True,
        "SECRET_KEY": "chave-de-teste",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{caminho_banco.as_posix()}",
    })
    yield aplicacao


@pytest.fixture(scope="session")
def cliente(app):
    return app.test_client()
