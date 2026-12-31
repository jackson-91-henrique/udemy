import json

import pytest

from app.api.routes import GRAFICOS


def _proibir_nan(valor):
    raise ValueError(f"JSON inválido: constante {valor} não é permitida")


def _json_estrito(texto):
    return json.loads(texto, parse_constant=_proibir_nan)


def test_resumo(client):
    resposta = client.get("/api/resumo")
    assert resposta.status_code == 200
    assert resposta.get_json()["total_mortes"] == 2535


@pytest.mark.parametrize("nome", sorted(GRAFICOS))
def test_cada_grafico_responde_json_valido(client, nome):
    resposta = client.get(f"/api/graficos/{nome}")
    assert resposta.status_code == 200
    assert resposta.is_json
    assert isinstance(_json_estrito(resposta.get_data(as_text=True)), dict)


def test_grafico_inexistente_devolve_lista_de_nomes(client):
    resposta = client.get("/api/graficos/nao-existe")
    assert resposta.status_code == 404
    assert "pobreza-estados" in resposta.get_json()["disponiveis"]


def test_rota_api_inexistente_devolve_json(client):
    resposta = client.get("/api/nada")
    assert resposta.status_code == 404
    assert resposta.is_json


def test_rotas_de_loja_nao_existem_mais(client):
    assert client.get("/api/loja/catalogo").status_code == 404
    assert client.get("/api/carrinho").status_code == 404
