def test_fluxo_api_gerar_confirmar_e_consultar(client, medicos):
    r = client.post("/api/escala/gerar", json={"ano": 2027, "mes": 7})
    assert r.status_code == 200
    assert r.get_json()["resumo"]["criados"] > 0

    r = client.post("/api/escala/confirmar", json={"ano": 2027, "mes": 7})
    assert r.status_code == 200
    assert r.get_json()["confirmados"] > 0

    dias = client.get("/api/escala?ano=2027&mes=7").get_json()["dias"]
    plantao_id = dias[0]["turnos"][0]["id"]
    assert client.get(f"/api/plantoes/{plantao_id}/candidatos").status_code == 200

    stats = client.get("/api/estatisticas?ano=2027&mes=7").get_json()
    assert len(stats) == len(medicos)


def test_api_erro_amigavel_para_plantao_inexistente(client, medicos):
    r = client.post("/api/trocas", json={"plantao_id": 999, "destino_id": 1})
    assert r.status_code == 404
    assert "erro" in r.get_json()


def test_api_periodo_invalido(client):
    r = client.get("/api/escala?ano=2027&mes=13")
    assert r.status_code == 400


def test_exportacoes_pdf_e_txt(client, medicos):
    client.post("/api/escala/gerar", json={"ano": 2027, "mes": 8})
    pdf = client.get("/escala/exportar/pdf?ano=2027&mes=8")
    assert pdf.status_code == 200
    assert pdf.mimetype == "application/pdf"
    assert pdf.data.startswith(b"%PDF")

    txt = client.get("/escala/exportar/txt?ano=2027&mes=8")
    assert txt.status_code == 200
    assert txt.mimetype == "text/plain"
    assert b"ESCALA DE PLANT" in txt.data

    assert client.get("/escala/exportar/doc?ano=2027&mes=8").status_code == 404
