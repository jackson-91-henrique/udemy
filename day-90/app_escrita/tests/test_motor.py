"""Testes das regras de tempo (sem janela, sem Tkinter)."""

import pytest

from app import config
from app.motor import MotorDeTempo


class Relogio:
    """Relógio falso: o tempo só anda quando o teste manda."""

    def __init__(self, inicio: float = 100.0) -> None:
        self.agora = inicio

    def __call__(self) -> float:
        return self.agora


def novo_motor():
    relogio = Relogio()
    return MotorDeTempo(relogio=relogio), relogio


def test_parado_nao_expira():
    motor, _ = novo_motor()
    situacao = motor.situacao()
    assert not situacao.ativo
    assert not situacao.expirado
    assert situacao.progresso == 1.0


def test_texto_expira_depois_do_limite():
    motor, relogio = novo_motor()
    motor.registrar_escrita()
    relogio.agora += config.LIMITE_INATIVIDADE - 0.1
    assert not motor.situacao().expirado
    relogio.agora += 0.2
    assert motor.situacao().expirado


def test_cada_tecla_reinicia_a_contagem():
    motor, relogio = novo_motor()
    motor.registrar_escrita()   # t = 0, prazo em 5
    relogio.agora += 4.0
    motor.registrar_escrita()   # t = 4, prazo em 9
    relogio.agora += 4.5        # t = 8.5
    assert not motor.situacao().expirado
    relogio.agora += 0.6        # t = 9.1
    assert motor.situacao().expirado


def test_alerta_so_aparece_nos_ultimos_dois_segundos():
    motor, relogio = novo_motor()
    motor.registrar_escrita()
    relogio.agora += 2.9        # faltam 2.1 s
    assert not motor.situacao().em_alerta
    relogio.agora += 0.2        # faltam 1.9 s
    assert motor.situacao().em_alerta


def test_nivel_do_alerta_cresce_de_zero_ate_quase_um():
    motor, relogio = novo_motor()
    motor.registrar_escrita()
    relogio.agora += config.LIMITE_INATIVIDADE - 2.0   # faltam 2.0 s
    assert motor.situacao().nivel_alerta == pytest.approx(0.0)
    relogio.agora += 1.0                               # faltam 1.0 s
    assert motor.situacao().nivel_alerta == pytest.approx(0.5)


def test_parar_desliga_a_contagem():
    motor, relogio = novo_motor()
    motor.registrar_escrita()
    motor.parar()
    relogio.agora += 60
    assert not motor.ativo
    assert not motor.situacao().expirado


def test_valores_invalidos_sao_recusados():
    with pytest.raises(ValueError):
        MotorDeTempo(limite=0)
    with pytest.raises(ValueError):
        MotorDeTempo(limite=5, aviso=6)
