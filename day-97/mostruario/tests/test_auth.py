DADOS = {
    "name": "Ana Souza",
    "email": "ana@gmail.com",
    "password": "segredo123",
    "confirm_password": "segredo123",
}


def test_cadastro_entra_automaticamente(client):
    resposta = client.post("/cadastro", data=DADOS, follow_redirects=True)
    texto = resposta.get_data(as_text=True)
    assert "Conta criada com sucesso" in texto
    assert "Meus pedidos" in texto


def test_login_depois_de_sair(cliente_logado):
    cliente_logado.post("/sair")
    resposta = cliente_logado.post(
        "/entrar",
        data={"email": "ana@gmail.com", "password": "segredo123"},
        follow_redirects=True,
    )
    assert "Olá, Ana" in resposta.get_data(as_text=True)


def test_senha_incorreta(cliente_logado):
    cliente_logado.post("/sair")
    resposta = cliente_logado.post(
        "/entrar",
        data={"email": "ana@gmail.com", "password": "errada"},
        follow_redirects=True,
    )
    assert "E-mail ou senha inválidos." in resposta.get_data(as_text=True)


def test_email_duplicado(cliente_logado):
    cliente_logado.post("/sair")
    resposta = cliente_logado.post("/cadastro", data=DADOS, follow_redirects=True)
    assert "Já existe uma conta" in resposta.get_data(as_text=True)


def test_senhas_diferentes(client):
    dados = dict(DADOS, confirm_password="outra123")
    resposta = client.post("/cadastro", data=dados)
    assert "As senhas não conferem." in resposta.get_data(as_text=True)


def test_pagina_protegida_redireciona_para_login(client):
    resposta = client.get("/minha-conta/pedidos")
    assert resposta.status_code == 302
    assert "/entrar" in resposta.headers["Location"]


def test_next_externo_e_ignorado_no_login(cliente_logado):
    cliente_logado.post("/sair")
    resposta = cliente_logado.post(
        "/entrar?next=https://site-externo.com",
        data={"email": "ana@gmail.com", "password": "segredo123"},
    )
    assert "site-externo" not in resposta.headers["Location"]
