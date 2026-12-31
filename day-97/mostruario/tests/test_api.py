def test_api_lista_todas_as_fotos(client):
    resposta = client.get("/api/fotos")
    assert resposta.status_code == 200
    fotos = resposta.get_json()
    assert len(fotos) == 8
    assert all(foto["preco"].startswith("R$") for foto in fotos)


def test_api_filtra_por_lugar(client):
    fotos = client.get("/api/fotos?lugar=fiordes-noruegueses").get_json()
    assert len(fotos) == 2


def test_api_lista_lugares(client):
    lugares = client.get("/api/lugares").get_json()
    assert len(lugares) == 4


def test_api_adiciona_ao_carrinho_e_calcula_total(client):
    foto = client.get("/api/fotos").get_json()[0]
    resposta = client.post("/api/carrinho/itens", json={"foto_id": foto["id"], "quantidade": 2})
    assert resposta.status_code == 201
    dados = resposta.get_json()
    assert dados["quantidade_total"] == 2
    assert dados["total_centavos"] == foto["preco_centavos"] * 2


def test_api_foto_inexistente(client):
    resposta = client.post("/api/carrinho/itens", json={"foto_id": 9999, "quantidade": 1})
    assert resposta.status_code == 404
    assert "erro" in resposta.get_json()


def test_api_quantidade_invalida(client):
    foto = client.get("/api/fotos").get_json()[0]
    resposta = client.post("/api/carrinho/itens", json={"foto_id": foto["id"], "quantidade": 0})
    assert resposta.status_code == 400


def test_api_remove_item(client):
    foto = client.get("/api/fotos").get_json()[0]
    client.post("/api/carrinho/itens", json={"foto_id": foto["id"], "quantidade": 1})
    resposta = client.delete(f"/api/carrinho/itens/{foto['id']}")
    assert resposta.get_json()["quantidade_total"] == 0
