import pytest


@pytest.mark.parametrize("caminho", ["/", "/escala", "/escala/medicos", "/escala/trocas"])
def test_paginas_carregam(client, medicos, caminho):
    resposta = client.get(caminho, follow_redirects=True)
    assert resposta.status_code == 200
    assert "Escala".encode() in resposta.data


def test_painel_mostra_escala_gerada(client, medicos):
    client.post("/api/escala/gerar", json={"ano": 2027, "mes": 9})
    resposta = client.get("/escala?ano=2027&mes=9")
    assert resposta.status_code == 200
    assert "Escala de Setembro de 2027".encode() in resposta.data
    assert "Ajustar".encode() in resposta.data


def test_pagina_de_medicos_tem_cadastro_senha_e_remocao(client, medicos):
    html = client.get("/escala/medicos").get_data(as_text=True)
    assert "Novo médico" in html
    assert "Alterar senha" in html
    assert "Remover" in html
    assert 'name="crm_numero"' in html and 'name="uf"' in html
