"""Testes do estado da janela: a área acompanha a página e para quando o tamanho muda."""
import time

import pytest

from app.bot.janela import JanelaMudou, calibracao_na_janela, estado_janela, exigir_area

CAL = {"x": 200, "y": 300, "largura": 1200, "altura": 300, "escala": 2.0,
       "origem": {"x": 1000, "y": 500}, "tamanho": {"w": 1400, "h": 700}}


def janela(**mudancas):
    base = {"x": 1000, "y": 500, "w": 1400, "h": 700, "visivel": True, "recebido_em": time.monotonic()}
    return {**base, **mudancas}


def test_estado_ok_quando_nada_mudou():
    assert estado_janela(CAL, janela()) == "ok"


def test_pagina_rolada_desloca_a_area_junto():
    area = calibracao_na_janela(CAL, janela(x=1010, y=440))
    assert area["x"] == CAL["x"] + 10
    assert area["y"] == CAL["y"] - 60


def test_tamanho_diferente_pede_calibracao():
    assert estado_janela(CAL, janela(w=1200)) == "tamanho"
    assert calibracao_na_janela(CAL, janela(h=500)) is None


def test_pequena_diferenca_de_tamanho_e_tolerada():
    assert estado_janela(CAL, janela(w=1402, h=699)) == "ok"


def test_jogo_fora_da_tela():
    assert estado_janela(CAL, janela(visivel=False)) == "fora_da_tela"


def test_pagina_que_parou_de_responder():
    assert estado_janela(CAL, janela(recebido_em=time.monotonic() - 10)) == "sem_janela"


def test_sem_calibracao_ou_sem_janela():
    assert estado_janela(None, janela()) == "sem_calibracao"
    assert estado_janela(CAL, None) == "sem_janela"


def test_exigir_area_lanca_o_motivo_certo():
    with pytest.raises(JanelaMudou) as erro:
        exigir_area(CAL, janela(w=900))
    assert erro.value.motivo == "tamanho"
    assert "calibre de novo" in erro.value.mensagem
