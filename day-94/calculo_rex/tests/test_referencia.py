"""Testes da referência: confere a tela e acha pequenos deslocamentos."""
import pytest
from PIL import Image, ImageOps

import app.bot.referencia as referencia_mod
from app.bot.calibracao import montar_calibracao
from app.bot.referencia import alinhar_referencia, fracao_diferente, invalidar_referencia, salvar_referencia
from tests.tela_falsa import captura_de, criar_tela

OX, OY, E = 100.0, 50.0, 2.0


@pytest.fixture
def cal():
    return montar_calibracao(round(OY + 93 * E), round(OY + 140 * E), round(OX + 94 * E),
                             {"x": 0, "y": 0}, {"w": 900, "h": 500})


def test_fracao_diferente_zero_para_a_mesma_imagem():
    imagem = criar_tela(OX, OY, E).convert("L")
    assert fracao_diferente(imagem, imagem) == 0


def test_mesmo_dinossauro_em_fundo_claro_e_escuro_e_igual():
    # O jogo inverte as cores: o dinossauro continua o mesmo, só muda de lado do contraste
    original = criar_tela(OX, OY, E).convert("L")
    invertida = ImageOps.invert(original)
    assert fracao_diferente(original, invertida) == pytest.approx(0, abs=0.001)


def test_tela_sem_objeto_e_ilegivel_e_nao_conta_como_layout_trocado():
    claro = Image.new("L", (50, 50), 247)
    escuro = Image.new("L", (50, 50), 26)
    assert fracao_diferente(claro, escuro) is None


def test_dinossauro_diferente_de_verdade_conta():
    original = criar_tela(OX, OY, E).convert("L")
    outra = criar_tela(OX + 40, OY, E).convert("L")  # o mesmo dino, deslocado 40 unidades
    caixa = (round(OX + 46 * E), round(OY + 88 * E), round(OX + 100 * E), round(OY + 116 * E))  # a região de referência
    assert fracao_diferente(original.crop(caixa), outra.crop(caixa)) > 0.3


def test_tela_igual_confere(monkeypatch, cal, app_teste):
    tela = criar_tela(OX, OY, E)
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(tela))
    salvar_referencia(cal)
    resultado = alinhar_referencia(cal)
    assert resultado["ok"] is True
    assert (resultado["dx"], resultado["dy"]) == (0, 0)


def test_pagina_deslocada_poucos_pixels_e_corrigida(monkeypatch, cal, app_teste):
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(criar_tela(OX, OY, E)))
    salvar_referencia(cal)
    # Conteúdo 4 px mais para cima: a área de captura precisa subir 4 px
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(criar_tela(OX, OY, E, deslocamento_y=4)))
    resultado = alinhar_referencia(cal)
    assert resultado["ok"] is True
    assert resultado["dy"] == -4


def test_rolagem_grande_nao_confere(monkeypatch, cal, app_teste):
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(criar_tela(OX, OY, E)))
    salvar_referencia(cal)
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(criar_tela(OX, OY, E, deslocamento_y=60)))
    assert alinhar_referencia(cal)["ok"] is False


def test_sem_referencia_nao_ha_conferencia(cal, app_teste):
    assert alinhar_referencia(cal) is None


def test_invalidar_remove_o_arquivo(monkeypatch, cal, app_teste):
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(criar_tela(OX, OY, E)))
    salvar_referencia(cal)
    invalidar_referencia()
    assert not referencia_mod.REFERENCIA_PATH.exists()


def test_tela_com_cores_invertidas_confere_com_a_referencia(monkeypatch, cal, app_teste):
    # Regressão: o jogo inverte as cores e a conferência achava que o layout tinha trocado
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(criar_tela(OX, OY, E)))
    salvar_referencia(cal)
    invertida = ImageOps.invert(criar_tela(OX, OY, E).convert("L"))
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(invertida))
    resultado = alinhar_referencia(cal)
    assert resultado["ok"] is True
    assert (resultado["dx"], resultado["dy"]) == (0, 0)
