"""Testes da janela Tkinter.

Precisam de uma tela. Sem tela, os testes são pulados. No Linux sem
monitor, rode com: xvfb-run -a python -m pytest
"""

import time
import tkinter as tk

import pytest

from app import config
from app.janela import JanelaEscrita
from app.motor import MotorDeTempo


class Evento:
    """Imita o evento de tecla do Tkinter (só os campos usados)."""

    def __init__(self, keysym: str, char: str = "") -> None:
        self.keysym = keysym
        self.char = char


class Relogio:
    def __init__(self) -> None:
        self.agora = 0.0

    def __call__(self) -> float:
        return self.agora


def agendamentos_pendentes(raiz: tk.Tk) -> int:
    lista = raiz.tk.call("after", "info")
    return len(raiz.tk.splitlist(lista))


def girar_eventos(raiz: tk.Tk, segundos: float) -> None:
    fim = time.monotonic() + segundos
    while time.monotonic() < fim:
        raiz.update()
        time.sleep(0.01)


@pytest.fixture
def janela():
    try:
        raiz = tk.Tk()
    except tk.TclError:
        pytest.skip("Sem tela disponível para testar a interface.")
    tela = JanelaEscrita(raiz)
    yield tela
    raiz.destroy()


def test_varias_teclas_mantem_um_unico_agendamento(janela):
    for _ in range(40):
        janela._ao_tecla(Evento("a", "a"))
    assert agendamentos_pendentes(janela.raiz) == 1


def test_shift_e_setas_nao_reiniciam_a_contagem(janela):
    janela._ao_tecla(Evento("Shift_L", ""))
    janela._ao_tecla(Evento("Left", ""))
    assert not janela.motor.ativo
    assert agendamentos_pendentes(janela.raiz) == 0


def test_texto_some_quando_o_tempo_acaba(janela):
    relogio = Relogio()
    janela.motor = MotorDeTempo(relogio=relogio)
    janela.texto.insert("1.0", "um dois três")
    janela._registrar_escrita()

    relogio.agora += config.LIMITE_INATIVIDADE + 0.1
    janela._tick()
    assert janela.apagando

    girar_eventos(janela.raiz, 1.0)
    assert janela._obter_texto() == ""
    assert not janela.apagando


def test_meta_atingida_deixa_o_texto_seguro(janela):
    janela.spin_meta.delete(0, "end")
    janela.spin_meta.insert(0, "10")
    janela.texto.insert("1.0", " ".join(["palavra"] * 10))
    janela._registrar_escrita()
    janela._tick()
    assert janela.concluido
    assert not janela.motor.ativo


def test_hardcore_bloqueia_backspace(janela):
    janela.modo_hardcore.set(True)
    janela.texto.insert("1.0", "abc")
    assert janela._ao_tecla(Evento("BackSpace", "\x08")) == "break"
    assert janela._obter_texto() == "abc"
