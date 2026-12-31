"""Testes das rotas da API. Não abrem nenhuma porta: chamam as funções direto."""

import pytest

from api import rotas
from api.inspiracoes import carregar_inspiracoes
from app import config


def test_configuracao_envia_as_regras_do_desafio():
    status, dados = rotas.responder("GET", "/api/config")

    assert status == 200
    assert dados["limiteInatividadeMs"] == 5000
    assert dados["janelaAvisoMs"] == 2000
    assert dados["metaPadrao"] == config.META_PALAVRAS_PADRAO


def test_inspiracao_sem_consulta_devolve_uma_frase_da_lista():
    status, dados = rotas.responder("GET", "/api/inspiracao")

    assert status == 200
    assert dados["frase"] in carregar_inspiracoes()


def test_inspiracao_nao_repete_a_anterior():
    anterior = carregar_inspiracoes()[0]

    for _ in range(30):
        status, dados = rotas.responder("GET", "/api/inspiracao", consulta={"anterior": anterior})
        assert status == 200
        assert dados["frase"] != anterior


def test_salvar_rascunho_grava_o_texto(tmp_path):
    status, dados = rotas.responder(
        "POST", "/api/rascunhos", corpo={"texto": "Olá, mundo"}, pasta_rascunhos=tmp_path
    )

    assert status == 201
    arquivo = tmp_path / dados["arquivo"]
    assert arquivo.read_text(encoding="utf-8") == "Olá, mundo"


@pytest.mark.parametrize(
    "corpo, status_esperado",
    [
        (None, 400),
        ({"outro": "campo"}, 400),
        ({"texto": 123}, 400),
        ({"texto": "   \n"}, 422),
        ({"texto": "a" * (config.LIMITE_CORPO_BYTES + 1)}, 413),
    ],
)
def test_salvar_recusa_pedidos_invalidos_sem_gravar_nada(tmp_path, corpo, status_esperado):
    status, dados = rotas.responder(
        "POST", "/api/rascunhos", corpo=corpo, pasta_rascunhos=tmp_path
    )

    assert status == status_esperado
    assert "erro" in dados
    assert list(tmp_path.iterdir()) == []


def test_rota_desconhecida_devolve_404():
    status, dados = rotas.responder("GET", "/api/nada")

    assert status == 404
    assert "erro" in dados
