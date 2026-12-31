def test_home_lista_as_fotos(client):
    html = client.get("/").get_data(as_text=True)
    assert "Vale do Pati ao amanhecer" in html
    assert "Aurora boreal sobre o fiorde" in html


def test_filtro_por_lugar(client):
    html = client.get("/?lugar=lencois-maranhenses").get_data(as_text=True)
    assert "Dunas ao entardecer" in html
    assert "Aurora boreal sobre o fiorde" not in html


def test_lugar_inexistente_retorna_404(client):
    assert client.get("/?lugar=nao-existe").status_code == 404


def test_pagina_da_foto_mostra_preco(client):
    html = client.get("/fotos/aurora-boreal").get_data(as_text=True)
    assert "R$ 159,90" in html


def test_foto_inexistente_retorna_404(client):
    resposta = client.get("/fotos/nao-existe")
    assert resposta.status_code == 404
    assert "Página não encontrada" in resposta.get_data(as_text=True)


def test_carrinho_vazio(client):
    assert "Seu carrinho está vazio" in client.get("/carrinho").get_data(as_text=True)


def test_paginas_publicas_respondem_200(client):
    for caminho in ["/", "/carrinho", "/entrar", "/cadastro", "/fotos/vale-do-pati-amanhecer"]:
        assert client.get(caminho).status_code == 200, caminho
