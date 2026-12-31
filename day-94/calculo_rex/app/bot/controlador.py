"""Controla o bot em segundo plano (usado pelo site e pela API)."""
import threading
from typing import Optional

from .jogador import JogadorRex

MENSAGEM_INICIAL = "Ligue o AI/Bot Mode depois de calibrar. O bot joga pela tela."


class ControladorBot:
    def __init__(self):
        self._trava = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._parar: Optional[threading.Event] = None
        self.janela: Optional[dict] = None   # última posição informada pela página
        self._estado = {
            "fase": "parado",
            "mensagem": MENSAGEM_INICIAL,
            "saltos": 0,
            "abaixadas": 0,
            "tempo": 0.0,
            "restante": None,
        }

    def atualizar_janela(self, janela: Optional[dict]) -> None:
        self.janela = janela

    def iniciar(self, obter_calibracao, contagem, ao_terminar_partida, obter_foco=None) -> bool:
        with self._trava:
            if self._esta_rodando():
                return False
            self._parar = threading.Event()
            jogador = JogadorRex(
                obter_calibracao, self._parar, self._atualizar, ao_terminar_partida, contagem,
                obter_foco=obter_foco,
            )
            self._estado.update(fase="contagem", mensagem="Preparando o bot...", saltos=0,
                                abaixadas=0, tempo=0.0, restante=contagem)
            self._thread = threading.Thread(target=jogador.executar, name="bot-rex", daemon=True)
            self._thread.start()
            return True

    def parar(self) -> None:
        with self._trava:
            if self._parar is not None:
                self._parar.set()

    def status(self) -> dict:
        with self._trava:
            return {**self._estado, "ativo": self._esta_rodando()}

    def _esta_rodando(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def _atualizar(self, fase: str, mensagem: str, **dados) -> None:
        with self._trava:
            self._estado["fase"] = fase
            self._estado["mensagem"] = mensagem
            for chave in ("saltos", "abaixadas", "tempo", "restante"):
                if chave in dados:
                    self._estado[chave] = dados[chave]
