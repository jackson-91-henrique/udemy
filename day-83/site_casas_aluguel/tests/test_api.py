"""API JSON: listagem, detalhe e autocompletar de bairros."""


def test_health(client):
    resposta = client.get("/api/health")
    assert resposta.status_code == 200
    assert resposta.get_json()["status"] == "ok"


def test_listar_casas_retorna_json_paginado(client, usuario_logado, cadastrar_casa):
    cadastrar_casa(usuario_logado, nome="Casa API", bairro="Jardim", valor_aluguel=1200)
    dados = client.get("/api/casas").get_json()
    assert dados["total"] == 1
    assert dados["itens"][0]["titulo"] == "Casa API"
    assert dados["itens"][0]["valor_formatado"] == "R$ 1.200"


def test_listar_casas_aceita_filtros(client, usuario_logado, cadastrar_casa):
    cadastrar_casa(usuario_logado, bairro="Jardim", valor_aluguel=1200)
    cadastrar_casa(usuario_logado, bairro="Centro", valor_aluguel=5000)
    dados = client.get("/api/casas?bairro=jardim").get_json()
    assert dados["total"] == 1
    dados = client.get("/api/casas?preco_max=2000").get_json()
    assert dados["total"] == 1


def test_detalhe_da_casa_inclui_contato_e_comodidades(client, usuario_logado, cadastrar_casa):
    casa_id = cadastrar_casa(usuario_logado, nome="Casa Detalhe", telefone_contato="31988887777", tem_garagem=True)
    dados = client.get(f"/api/casas/{casa_id}").get_json()
    assert dados["telefone_contato"] == "31988887777"
    assert dados["comodidades"]["tem_garagem"] is True
    assert dados["anunciante"] == "Ana"


def test_detalhe_inexistente_devolve_json_404(client):
    resposta = client.get("/api/casas/9999")
    assert resposta.status_code == 404
    assert resposta.is_json


def test_autocompletar_de_bairros(client, usuario_logado, cadastrar_casa):
    cadastrar_casa(usuario_logado, bairro="Savassi")
    cadastrar_casa(usuario_logado, bairro="Santo Antônio")
    cadastrar_casa(usuario_logado, bairro="Centro")
    dados = client.get("/api/bairros?q=sa").get_json()
    assert sorted(dados["bairros"]) == ["Santo Antônio", "Savassi"]
