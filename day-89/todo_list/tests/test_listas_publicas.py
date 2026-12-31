"""Testes das listas públicas e privadas, das regras de acesso e da página de listas."""
import json
import re

import pytest

from tests.conftest import criar_usuario, entrar


@pytest.fixture()
def visitante(app):
    """Cliente sem login, como uma pessoa que nunca entrou."""
    return app.test_client()


@pytest.fixture()
def cliente_beto(app):
    criar_usuario(app, nome="Beto Lima", email="beto@exemplo.com")
    cliente = app.test_client()
    entrar(cliente, email="beto@exemplo.com")
    return cliente


def _dados_da_pagina(html: str) -> dict:
    encontrado = re.search(r'<script id="dados-iniciais" type="application/json">(.*?)</script>', html, re.S)
    assert encontrado, "Bloco de dados iniciais não encontrado na página"
    return json.loads(encontrado.group(1))


def test_lista_publica_aparece_para_visitante(cliente_logado, visitante):
    criada = cliente_logado.post("/api/listas", json={"nome": "Roteiro de Lisboa", "publica": True}).get_json()

    publicas = visitante.get("/api/listas/publicas").get_json()
    item = next(lista for lista in publicas if lista["id"] == criada["id"])

    assert item["nome"] == "Roteiro de Lisboa"
    assert item["publica"] is True
    assert item["minha"] is False
    assert item["autor"] == "Ana"  # só o primeiro nome aparece


def test_lista_privada_nao_aparece_para_visitante(cliente_logado, visitante):
    criada = cliente_logado.post("/api/listas", json={"nome": "Planos secretos", "publica": False}).get_json()

    nomes = [lista["nome"] for lista in visitante.get("/api/listas/publicas").get_json()]

    assert "Planos secretos" not in nomes
    assert visitante.get(f"/api/listas/{criada['id']}").status_code == 404


def test_lista_publica_e_marcada_como_minha_para_a_dona(cliente_logado):
    criada = cliente_logado.post("/api/listas", json={"nome": "Minha pública", "publica": True}).get_json()

    item = next(lista for lista in cliente_logado.get("/api/listas/publicas").get_json()
                if lista["id"] == criada["id"])

    assert item["minha"] is True


def test_criar_sem_campo_publica_gera_lista_privada(cliente_logado):
    resposta = cliente_logado.post("/api/listas", json={"nome": "Padrão"})

    assert resposta.get_json()["publica"] is False


def test_criar_com_publica_invalida_retorna_erro(cliente_logado):
    resposta = cliente_logado.post("/api/listas", json={"nome": "Teste", "publica": "sim"})

    assert resposta.status_code == 400
    assert "publica" in resposta.get_json()["erro"]


def test_dona_alterna_publicidade_e_a_lista_entra_e_sai_de_publicas(cliente_logado, visitante):
    criada = cliente_logado.post("/api/listas", json={"nome": "Alternar"}).get_json()
    lista_id = criada["id"]

    ligada = cliente_logado.patch(f"/api/listas/{lista_id}", json={"publica": True})
    assert ligada.status_code == 200
    assert ligada.get_json()["publica"] is True
    assert lista_id in [lista["id"] for lista in visitante.get("/api/listas/publicas").get_json()]

    desligada = cliente_logado.patch(f"/api/listas/{lista_id}", json={"publica": False})
    assert desligada.get_json()["publica"] is False
    assert lista_id not in [lista["id"] for lista in visitante.get("/api/listas/publicas").get_json()]


def test_patch_publica_exige_verdadeiro_ou_falso(cliente_logado):
    lista = cliente_logado.post("/api/listas", json={"nome": "Validação"}).get_json()

    assert cliente_logado.patch(f"/api/listas/{lista['id']}", json={"publica": "sim"}).status_code == 400
    assert cliente_logado.patch(f"/api/listas/{lista['id']}", json={}).status_code == 400


def test_outra_pessoa_nao_altera_lista_publica(cliente_logado, cliente_beto):
    lista = cliente_logado.post("/api/listas", json={"modelo": "rotina", "publica": True}).get_json()
    lista_id = lista["id"]
    tarefa_id = lista["tarefas"][0]["id"]

    assert cliente_beto.get(f"/api/listas/{lista_id}").status_code == 200  # pode ver
    assert cliente_beto.patch(f"/api/listas/{lista_id}", json={"publica": False}).status_code == 404
    assert cliente_beto.post(f"/api/listas/{lista_id}/tarefas", json={"texto": "Intrusa"}).status_code == 404
    assert cliente_beto.patch(f"/api/tarefas/{tarefa_id}", json={"concluida": True}).status_code == 404
    assert cliente_beto.delete(f"/api/tarefas/{tarefa_id}").status_code == 404
    assert cliente_beto.delete(f"/api/listas/{lista_id}").status_code == 404

    depois = cliente_logado.get("/api/listas").get_json()[0]
    assert depois["publica"] is True
    assert len(depois["tarefas"]) == 6
    assert all(tarefa["concluida"] is False for tarefa in depois["tarefas"])


def test_lista_privada_de_outra_pessoa_nao_e_visivel(cliente_logado, cliente_beto):
    lista = cliente_logado.post("/api/listas", json={"nome": "Só minha"}).get_json()

    assert cliente_beto.get(f"/api/listas/{lista['id']}").status_code == 404
    assert cliente_beto.post(f"/api/listas/{lista['id']}/copiar", json={}).status_code == 404


def test_copiar_lista_publica_cria_copia_pendente_para_quem_copia(cliente_logado, cliente_beto):
    original = cliente_logado.post("/api/listas", json={"modelo": "compras", "publica": True}).get_json()
    cliente_logado.patch(f"/api/tarefas/{original['tarefas'][0]['id']}", json={"concluida": True})

    resposta = cliente_beto.post(f"/api/listas/{original['id']}/copiar", json={"publica": False})
    copia = resposta.get_json()

    assert resposta.status_code == 201
    assert copia["id"] != original["id"]
    assert copia["nome"] == "Lista de compras"
    assert copia["minha"] is True
    assert copia["publica"] is False
    assert len(copia["tarefas"]) == 9
    assert all(tarefa["concluida"] is False for tarefa in copia["tarefas"])

    # A lista original de Ana continua igual
    ana = cliente_logado.get("/api/listas").get_json()[0]
    assert sum(tarefa["concluida"] for tarefa in ana["tarefas"]) == 1


def test_copia_pode_ser_criada_publica(cliente_logado, cliente_beto):
    original = cliente_logado.post("/api/listas", json={"nome": "Receitas", "publica": True}).get_json()

    copia = cliente_beto.post(f"/api/listas/{original['id']}/copiar", json={"publica": True}).get_json()

    assert copia["publica"] is True
    assert copia["autor"] == "Beto"


def test_visitante_nao_pode_copiar_pela_api(cliente_logado, visitante):
    lista = cliente_logado.post("/api/listas", json={"nome": "Pública", "publica": True}).get_json()

    assert visitante.post(f"/api/listas/{lista['id']}/copiar", json={}).status_code == 401


def test_pagina_lista_mostra_publicas_sem_login(cliente_logado, visitante):
    cliente_logado.post("/api/listas", json={"nome": "Mudança de casa", "publica": True})

    dados = _dados_da_pagina(visitante.get("/lista").get_data(as_text=True))

    assert dados["autenticado"] is False
    assert dados["listas"] == []
    assert "Mudança de casa" in [lista["nome"] for lista in dados["publicas"]]


def test_pagina_lista_nao_expoe_listas_privadas_a_visitantes(cliente_logado, visitante):
    cliente_logado.post("/api/listas", json={"nome": "Segredo do dia", "publica": False})

    html = visitante.get("/lista").get_data(as_text=True)

    assert "Segredo do dia" not in html


def test_pagina_lista_separa_suas_listas_e_publicas_da_dona(cliente_logado):
    cliente_logado.post("/api/listas", json={"nome": "Privada X", "publica": False})
    cliente_logado.post("/api/listas", json={"nome": "Publica Y", "publica": True})

    dados = _dados_da_pagina(cliente_logado.get("/lista").get_data(as_text=True))

    minhas = {lista["nome"]: lista["publica"] for lista in dados["listas"]}
    assert minhas == {"Privada X": False, "Publica Y": True}
    publicas = {lista["nome"]: lista["minha"] for lista in dados["publicas"]}
    assert publicas == {"Publica Y": True}  # a lista aparece também em Listas prontas
