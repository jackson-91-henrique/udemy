"""Busca por bairro, por valor, filtros e paginação."""


def test_busca_por_bairro_encontra_so_o_bairro(client, usuario_logado, cadastrar_casa):
    cadastrar_casa(usuario_logado, nome="Casa Savassi", bairro="Savassi", valor_aluguel=2000)
    cadastrar_casa(usuario_logado, nome="Casa Centro", bairro="Centro", valor_aluguel=900)
    resposta = client.get("/buscar?modo=bairro&bairro=savassi")
    assert resposta.status_code == 200
    assert b"Casa Savassi" in resposta.data
    assert b"Casa Centro" not in resposta.data


def test_busca_por_valor_respeita_faixa(client, usuario_logado, cadastrar_casa):
    cadastrar_casa(usuario_logado, nome="Barata", valor_aluguel=800)
    cadastrar_casa(usuario_logado, nome="Media", valor_aluguel=1500)
    cadastrar_casa(usuario_logado, nome="Mansao Luxuosa", valor_aluguel=4000)
    resposta = client.get("/buscar?modo=valor&preco_min=1000&preco_max=2000")
    assert b"Media" in resposta.data
    assert b"Barata" not in resposta.data
    assert b"Mansao Luxuosa" not in resposta.data


def test_busca_sem_resultado_mostra_mensagem(client, usuario_logado, cadastrar_casa):
    cadastrar_casa(usuario_logado, bairro="Centro")
    resposta = client.get("/buscar?modo=bairro&bairro=inexistente")
    assert "Nenhuma casa encontrada".encode() in resposta.data


def test_ordenacao_por_menor_preco(client, usuario_logado, cadastrar_casa):
    cadastrar_casa(usuario_logado, nome="Mansao Luxuosa", valor_aluguel=3000)
    cadastrar_casa(usuario_logado, nome="Barata", valor_aluguel=500)
    resposta = client.get("/buscar?ordem=menor_preco")
    html = resposta.data.decode()
    assert html.index("Barata") < html.index("Mansao Luxuosa")


def test_filtro_de_situacao_mostra_so_alugadas(client, usuario_logado, cadastrar_casa):
    cadastrar_casa(usuario_logado, nome="Livre", status="disponivel")
    cadastrar_casa(usuario_logado, nome="Ocupada", status="alugada")
    resposta = client.get("/buscar?status=alugada")
    assert b"Ocupada" in resposta.data
    assert b"Livre" not in resposta.data


def test_paginacao_divide_resultados(client, usuario_logado, cadastrar_casa):
    # 11 casas com 9 por página: a página 1 tem 9 cards e a página 2 tem 2
    for i in range(11):
        cadastrar_casa(usuario_logado, nome=f"Casa {i:02d}", valor_aluguel=1000 + i)
    primeira = client.get("/buscar?ordem=menor_preco").data.decode()
    segunda = client.get("/buscar?ordem=menor_preco&pagina=2").data.decode()
    assert "Próxima" in primeira
    assert primeira.count('class="card-casa"') == 9
    assert segunda.count('class="card-casa"') == 2
    assert "Casa 08" in primeira and "Casa 09" in segunda


def test_parametros_invalidos_nao_quebram_a_busca(client):
    resposta = client.get("/buscar?modo=xyz&preco_min=abc&pagina=-3&ordem=nada")
    assert resposta.status_code == 200
