"""Testes das teclas que contam como escrita e das funções de cor."""

import pytest

from app.cores import (
    ALERTA_CLARO,
    ALERTA_ESCURO,
    cor_alerta,
    cor_texto_legivel,
    hex_para_rgb,
    misturar,
)
from app.teclas import eh_tecla_de_escrita


@pytest.mark.parametrize(
    "keysym, caractere",
    [("a", "a"), ("space", " "), ("Return", "\r"), ("BackSpace", "\x08"), ("1", "1")],
)
def test_teclas_que_escrevem_contam(keysym, caractere):
    assert eh_tecla_de_escrita(keysym, caractere)


@pytest.mark.parametrize(
    "keysym, caractere",
    [
        ("Shift_L", ""),
        ("Shift_R", ""),
        ("Left", ""),
        ("Control_L", ""),
        ("Escape", "\x1b"),
        ("F5", ""),
        ("c", "\x03"),  # Ctrl+C
        ("s", "\x13"),  # Ctrl+S
    ],
)
def test_teclas_de_controle_nao_contam(keysym, caractere):
    assert not eh_tecla_de_escrita(keysym, caractere)


def test_misturar_no_meio_do_caminho():
    assert misturar("#000000", "#FFFFFF", 0.5) == "#808080"


def test_alerta_comeca_claro_e_termina_escuro():
    assert cor_alerta(0.0) == ALERTA_CLARO
    assert cor_alerta(1.0) == ALERTA_ESCURO
    assert hex_para_rgb(cor_alerta(0.0))[0] > hex_para_rgb(cor_alerta(1.0))[0]


def test_texto_fica_legivel_sobre_o_alerta():
    assert cor_texto_legivel(cor_alerta(0.0)) == "#111827"
    assert cor_texto_legivel(cor_alerta(1.0)) == "#FFFFFF"


def test_cor_invalida_levanta_erro():
    with pytest.raises(ValueError):
        hex_para_rgb("#123")
