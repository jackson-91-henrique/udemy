"""Fixtures compartilhadas pelos testes."""
import pytest

from app import create_app
from app.extensions import db
from app.models import Usuario

EMAIL_PADRAO = "ana@exemplo.com"
SENHA_PADRAO = "senha-segura-123"


@pytest.fixture()
def app():
    aplicacao = create_app("testing")
    yield aplicacao
    with aplicacao.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def criar_usuario(app, nome="Ana Souza", email=EMAIL_PADRAO, senha=SENHA_PADRAO):
    """Cria um usuário no banco de teste e devolve o seu id."""
    with app.app_context():
        usuario = Usuario(nome=nome, email=email)
        usuario.definir_senha(senha)
        db.session.add(usuario)
        db.session.commit()
        return usuario.id


def entrar(client, email=EMAIL_PADRAO, senha=SENHA_PADRAO):
    return client.post("/entrar", data={"email": email, "senha": senha})


@pytest.fixture()
def usuario_id(app):
    return criar_usuario(app)


@pytest.fixture()
def cliente_logado(client, usuario_id):
    entrar(client)
    return client
