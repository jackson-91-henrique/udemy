"""Testes de cadastro, entrada e saída. O uso sem conta continua liberado."""
from app.extensions import db
from app.models import Usuario
from tests.conftest import EMAIL_PADRAO, SENHA_PADRAO, criar_usuario, entrar


def test_cadastro_cria_conta_com_senha_protegida_e_entra(app, client):
    resposta = client.post("/cadastro", data={
        "nome": "Bruno Lima",
        "email": "Bruno@Exemplo.com",
        "senha": "senha-forte-1",
        "confirmar_senha": "senha-forte-1",
    })

    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith("/lista")

    with app.app_context():
        usuario = db.session.execute(
            db.select(Usuario).filter_by(email="bruno@exemplo.com")
        ).scalar_one()
        assert usuario.nome == "Bruno Lima"
        assert usuario.senha_hash != "senha-forte-1"
        assert usuario.verificar_senha("senha-forte-1")

    assert client.get("/api/sessao").get_json()["autenticado"] is True


def test_cadastro_rejeita_email_repetido(app, client):
    criar_usuario(app)
    resposta = client.post("/cadastro", data={
        "nome": "Outra Pessoa",
        "email": EMAIL_PADRAO,
        "senha": "senha-forte-1",
        "confirmar_senha": "senha-forte-1",
    })

    assert resposta.status_code == 200
    assert "Já existe uma conta com este e-mail" in resposta.get_data(as_text=True)


def test_cadastro_rejeita_senhas_diferentes(client):
    resposta = client.post("/cadastro", data={
        "nome": "Carla Dias",
        "email": "carla@exemplo.com",
        "senha": "senha-forte-1",
        "confirmar_senha": "outra-senha-2",
    })

    assert resposta.status_code == 200
    assert "As senhas não coincidem." in resposta.get_data(as_text=True)


def test_entrada_com_senha_correta(app, client, usuario_id):
    resposta = entrar(client)

    assert resposta.status_code == 302
    assert client.get("/api/sessao").get_json()["usuario"]["id"] == usuario_id


def test_entrada_com_senha_errada_mostra_mensagem(client, usuario_id):
    resposta = entrar(client, senha="senha-errada-000")

    assert resposta.status_code == 200
    assert "E-mail ou senha incorretos" in resposta.get_data(as_text=True)
    assert client.get("/api/sessao").get_json()["autenticado"] is False


def test_saida_encerra_a_sessao(cliente_logado):
    resposta = cliente_logado.post("/sair")

    assert resposta.status_code == 302
    assert cliente_logado.get("/api/sessao").get_json()["autenticado"] is False


def test_usuario_logado_nao_ve_formularios_de_entrada(cliente_logado):
    resposta = cliente_logado.get("/entrar")

    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith("/lista")


def test_senha_nunca_fica_em_texto_puro(app, usuario_id):
    with app.app_context():
        usuario = db.session.get(Usuario, usuario_id)
        assert usuario is not None
        assert usuario.senha_hash != SENHA_PADRAO
        assert usuario.verificar_senha(SENHA_PADRAO)
