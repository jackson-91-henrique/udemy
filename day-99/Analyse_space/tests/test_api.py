def test_health_responde_ok(cliente):
    resposta = cliente.get("/api/health")
    assert resposta.status_code == 200
    assert resposta.get_json()["status"] == "ok"


def test_lista_os_14_foguetes_com_estatisticas(cliente):
    foguetes = cliente.get("/api/foguetes").get_json()
    assert len(foguetes) == 14
    slugs = {f["slug"] for f in foguetes}
    assert {"falcon-9", "starship", "saturn-v", "soyuz-2"} <= slugs
    assert all(f["imagem"].startswith("/static/fotos/foguetes/") for f in foguetes)


def test_filtra_foguetes_por_status(cliente):
    aposentados = cliente.get("/api/foguetes?status=Aposentado").get_json()
    assert aposentados and all(f["status"] == "Aposentado" for f in aposentados)


def test_detalhe_do_falcon_9_traz_historico(cliente):
    dados = cliente.get("/api/foguetes/falcon-9").get_json()
    assert dados["nome"] == "Falcon 9"
    assert dados["total_lancamentos"] == 714
    assert dados["primeiro_lancamento"].startswith("2010-06-04")
    assert len(dados["ultimos_lancamentos"]) == 10


def test_foguete_inexistente_devolve_json_404(cliente):
    resposta = cliente.get("/api/foguetes/nao-existe")
    assert resposta.status_code == 404
    assert "erro" in resposta.get_json()


def test_lancamentos_paginados(cliente):
    dados = cliente.get("/api/lancamentos").get_json()
    assert dados["total"] == 5820
    assert dados["pagina"] == 1
    assert len(dados["itens"]) == 25
    assert dados["paginas"] == 233


def test_lancamentos_por_pagina_tem_limite(cliente):
    dados = cliente.get("/api/lancamentos?por_pagina=500").get_json()
    assert len(dados["itens"]) == 100


def test_filtro_por_foguete_e_por_periodo(cliente):
    assert cliente.get("/api/lancamentos?foguete=falcon-9").get_json()["total"] == 714
    assert cliente.get("/api/lancamentos?ano_inicio=2025&ano_fim=2026").get_json()["total"] == 642


def test_filtro_por_resultado(cliente):
    assert cliente.get("/api/lancamentos?resultado=sucesso").get_json()["total"] == 5318
    assert cliente.get("/api/lancamentos?resultado=falha").get_json()["total"] == 502


def test_busca_por_texto(cliente):
    dados = cliente.get("/api/lancamentos?q=Starlink").get_json()
    assert dados["total"] > 0
    assert all("Starlink" in (item["missao"] + item["foguete"]) or "Starlink" in item["missao"] for item in dados["itens"])


def test_detalhe_de_lancamento_e_404(cliente):
    assert cliente.get("/api/lancamentos/1").get_json()["id"] == 1
    assert cliente.get("/api/lancamentos/999999").status_code == 404


def test_organizacoes_e_analise(cliente):
    organizacoes = cliente.get("/api/organizacoes").get_json()
    assert "SpaceX" in organizacoes
    analise = cliente.get("/api/analise/resumo").get_json()
    assert analise["resumo"]["total_lancamentos"] == 5820
    assert analise["top_paises"][0]["nome"] == "EUA"
