import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.extensions import db
from app.models import Medico

HASH_DEMO = generate_password_hash("123456")


@pytest.fixture
def app(tmp_path):
    """Aplicação com banco temporário em arquivo (não toca o banco real)."""
    uri = "sqlite:///" + (tmp_path / "teste.db").as_posix()
    aplicacao = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": uri}, seed=False)
    with aplicacao.app_context():
        yield aplicacao
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def medicos(app):
    lista = [
        Medico(nome=f"Médico {i:02d}", crm=f"CRM-T{i:04d}", especialidade="Teste",
               senha_hash=HASH_DEMO, ativo=True)
        for i in range(1, 17)
    ]
    db.session.add_all(lista)
    db.session.commit()
    return lista
