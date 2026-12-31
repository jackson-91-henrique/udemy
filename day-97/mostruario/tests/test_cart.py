def test_fluxo_adicionar_atualizar_e_remover(client, foto_id):
    resposta = client.post(
        f"/carrinho/adicionar/{foto_id}",
        data={"quantidade": 1, "next": "/carrinho"},
        follow_redirects=True,
    )
    assert "foi adicionada ao carrinho" in resposta.get_data(as_text=True)

    client.post(f"/carrinho/atualizar/{foto_id}", data={"quantidade": 3})
    dados = client.get("/api/carrinho").get_json()
    assert dados["quantidade_total"] == 3
    assert dados["itens"][0]["quantidade"] == 3

    client.post(f"/carrinho/remover/{foto_id}")
    assert client.get("/api/carrinho").get_json()["itens"] == []


def test_quantidade_tem_limite(client, foto_id):
    client.post(f"/carrinho/adicionar/{foto_id}", data={"quantidade": 999})
    assert client.get("/api/carrinho").get_json()["quantidade_total"] == 10


def test_redirecionamento_externo_e_bloqueado(client, foto_id):
    resposta = client.post(
        f"/carrinho/adicionar/{foto_id}",
        data={"quantidade": 1, "next": "https://site-externo.com"},
    )
    assert resposta.headers["Location"].endswith("/carrinho")


def test_carrinho_mostra_o_item_adicionado(client, foto_id):
    client.post(f"/carrinho/adicionar/{foto_id}", data={"quantidade": 1})
    html = client.get("/carrinho").get_data(as_text=True)
    assert "Vale do Pati ao amanhecer" in html
    assert "Entrar para finalizar" in html
