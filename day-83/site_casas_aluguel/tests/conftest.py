"""Configuração compartilhada dos testes (fixtures)."""
import io

import pytest
from PIL import Image
from sqlalchemy import select

from app import create_app
from app.config import ConfigTeste
from app.extensions import db
from app.models import Casa, Usuario


@pytest.fixture
def app(tmp_path):
    """Aplicação isolada: banco em memória e fotos numa pasta temporária."""
    pasta_fotos = tmp_path / "fotos"

    class ConfigIsolada(ConfigTeste):
        PASTA_FOTOS = str(pasta_fotos)
        PASTA_FOTOS_CASAS = str(pasta_fotos / "casas")
        PASTA_FOTOS_PERFIS = str(pasta_fotos / "perfis")

    aplicacao = create_app(ConfigIsolada)
    yield aplicacao
    with aplicacao.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def criar_usuario(app):
    def _criar(nome="Ana Teste", email="ana@teste.com", senha="123456"):
        with app.app_context():
            usuario = Usuario(nome=nome, email=email)
            usuario.definir_senha(senha)
            db.session.add(usuario)
            db.session.commit()
            return usuario.id

    return _criar


@pytest.fixture
def usuario_logado(app, client, criar_usuario):
    """Cria um usuário e faz login. Retorna o id dele."""
    uid = criar_usuario()
    client.post("/entrar", data={"email": "ana@teste.com", "senha": "123456"})
    return uid


@pytest.fixture
def cadastrar_casa(app):
    """Cria uma casa direto no banco (atalho para preparar os testes)."""
    def _cadastrar(proprietario_id, **campos):
        dados = dict(tipo="Casa", valor_aluguel=1000, telefone_contato="11999999999", status="disponivel")
        dados.update(campos)
        with app.app_context():
            casa = Casa(proprietario_id=proprietario_id, **dados)
            db.session.add(casa)
            db.session.commit()
            return casa.id

    return _cadastrar


@pytest.fixture
def contar_casas(app):
    def _contar():
        with app.app_context():
            return len(db.session.scalars(select(Casa)).all())

    return _contar


def imagem_png(tamanho=(400, 300), cor=(30, 64, 175)):
    buffer = io.BytesIO()
    Image.new("RGB", tamanho, cor).save(buffer, format="PNG")
    buffer.seek(0)
    return buffer
