"""Testes das páginas HTML, dos cabeçalhos de segurança e dos arquivos estáticos."""


def test_pagina_inicial_leva_o_titulo_ao_cadastro_para_visitantes(client):
    resposta = client.get("/")
    html = resposta.get_data(as_text=True)

    assert resposta.status_code == 200
    assert 'href="/cadastro"' in html
    assert "Começar sem conta" in html


def test_lista_funciona_sem_login(client):
    resposta = client.get("/lista")
    html = resposta.get_data(as_text=True)

    assert resposta.status_code == 200
    assert 'id="dados-iniciais"' in html
    assert '"autenticado": false' in html
    assert "Listas prontas" in html


def test_paginas_de_cadastro_e_entrada(client):
    cadastro = client.get("/cadastro").get_data(as_text=True)
    entrada = client.get("/entrar").get_data(as_text=True)

    assert "Criar conta" in cadastro
    assert "Entrar" in entrada
    assert 'name="csrf_token"' not in cadastro  # CSRF desativado nos testes


def test_pagina_inexistente_mostra_erro_amigavel(client):
    resposta = client.get("/pagina-que-nao-existe")

    assert resposta.status_code == 404
    assert "Não encontramos a página" in resposta.get_data(as_text=True)


def test_cabecalhos_de_seguranca(client):
    resposta = client.get("/")

    assert resposta.headers["X-Content-Type-Options"] == "nosniff"
    assert resposta.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in resposta.headers["Content-Security-Policy"]


def test_tipos_mime_dos_arquivos_estaticos(client):
    assert client.get("/static/js/lista.js").mimetype == "application/javascript"
    assert client.get("/static/css/style.css").mimetype == "text/css"
    assert client.get("/static/img/ilustracao.svg").mimetype == "image/svg+xml"


def test_favicon_redireciona_para_o_arquivo_ico(client):
    resposta = client.get("/favicon.ico")

    assert resposta.status_code == 301
    assert resposta.headers["Location"].endswith("/static/favicon/favicon.ico")
