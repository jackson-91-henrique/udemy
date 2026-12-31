"""Cadastro, login e logout."""
from app.extensions import db
from app.models import Usuario


def test_pagina_inicial_abre_sem_login(client):
    resposta = client.get("/")
    assert resposta.status_code == 200
    assert "Alugue Sua Casa".encode() in resposta.data


def test_cadastro_cria_usuario_e_faz_login(client, app):
    resposta = client.post(
        "/cadastro",
        data={"nome": "Bruno Silva", "email": "Bruno@Teste.com", "senha": "123456", "confirmar_senha": "123456"},
    )
    assert resposta.status_code == 302
    with app.app_context():
        usuario = db.session.scalar(db.select(Usuario).where(Usuario.email == "bruno@teste.com"))
        assert usuario is not None
        assert usuario.verificar_senha("123456")
        assert usuario.senha_hash != "123456"  # a senha nunca fica em texto puro


def test_cadastro_nao_aceita_email_repetido(client, criar_usuario):
    criar_usuario(email="ana@teste.com")
    resposta = client.post(
        "/cadastro",
        data={"nome": "Outra", "email": "ana@teste.com", "senha": "123456", "confirmar_senha": "123456"},
    )
    assert resposta.status_code == 200
    assert "já tem uma conta".encode() in resposta.data


def test_cadastro_exige_senhas_iguais(client):
    resposta = client.post(
        "/cadastro",
        data={"nome": "Ana", "email": "ana2@teste.com", "senha": "123456", "confirmar_senha": "654321"},
    )
    assert resposta.status_code == 200
    assert "não coincidem".encode() in resposta.data


def test_login_com_senha_errada_mostra_erro(client, criar_usuario):
    criar_usuario()
    resposta = client.post("/entrar", data={"email": "ana@teste.com", "senha": "errada"})
    assert resposta.status_code == 200
    assert "E-mail ou senha incorretos".encode() in resposta.data


def test_login_correto_redireciona_para_o_painel(client, criar_usuario):
    criar_usuario()
    resposta = client.post("/entrar", data={"email": "ana@teste.com", "senha": "123456"})
    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith("/painel/")


def test_login_nao_redireciona_para_site_externo(client, criar_usuario):
    criar_usuario()
    resposta = client.post(
        "/entrar?next=https://site-malicioso.com",
        data={"email": "ana@teste.com", "senha": "123456"},
    )
    assert resposta.status_code == 302
    assert "site-malicioso" not in resposta.headers["Location"]


def test_logout_exige_post(client, usuario_logado):
    assert client.get("/sair").status_code == 405
    resposta = client.post("/sair")
    assert resposta.status_code == 302


def test_painel_redireciona_visitante_para_login(client):
    resposta = client.get("/painel/")
    assert resposta.status_code == 302
    assert "/entrar" in resposta.headers["Location"]
