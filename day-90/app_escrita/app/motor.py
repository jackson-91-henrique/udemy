"""Regras do tempo: quanto falta, quando avisar e quando apagar.

Este módulo não usa Tkinter. A janela (app/janela.py) agenda os
after() e after_cancel(); aqui guardamos apenas o prazo final.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable, Optional

from app import config

Relogio = Callable[[], float]


@dataclass(frozen=True)
class Situacao:
    """Foto do estado do tempo em um instante."""

    restante: float       # segundos que faltam para o texto sumir
    progresso: float      # 1.0 = barra cheia, 0.0 = acabou
    ativo: bool           # a contagem está rodando?
    expirado: bool        # chegou a zero?
    em_alerta: bool       # dentro da janela de aviso?
    nivel_alerta: float   # 0.0 = vermelho claro ... 1.0 = vermelho escuro


class MotorDeTempo:
    """Guarda o prazo em que o texto será apagado."""

    def __init__(
        self,
        limite: float = config.LIMITE_INATIVIDADE,
        aviso: float = config.JANELA_AVISO,
        relogio: Relogio = time.monotonic,
    ) -> None:
        if limite <= 0:
            raise ValueError("O limite precisa ser maior que zero.")
        if not 0 <= aviso <= limite:
            raise ValueError("A janela de aviso precisa ficar entre 0 e o limite.")
        self.limite = float(limite)
        self.aviso = float(aviso)
        self._relogio = relogio
        self._prazo: Optional[float] = None

    @property
    def ativo(self) -> bool:
        return self._prazo is not None

    def registrar_escrita(self) -> None:
        """Reinicia a contagem. Chame a cada tecla que de fato escreve."""
        self._prazo = self._relogio() + self.limite

    def parar(self) -> None:
        self._prazo = None

    def situacao(self) -> Situacao:
        if self._prazo is None:
            return Situacao(
                restante=self.limite,
                progresso=1.0,
                ativo=False,
                expirado=False,
                em_alerta=False,
                nivel_alerta=0.0,
            )

        restante = max(0.0, self._prazo - self._relogio())
        expirado = restante <= 0.0
        em_alerta = (not expirado) and restante <= self.aviso

        nivel = 0.0
        if em_alerta and self.aviso > 0:
            nivel = min(1.0, max(0.0, 1.0 - restante / self.aviso))

        return Situacao(
            restante=restante,
            progresso=restante / self.limite,
            ativo=True,
            expirado=expirado,
            em_alerta=em_alerta,
            nivel_alerta=nivel,
        )
