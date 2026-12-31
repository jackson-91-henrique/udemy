"""Estado da janela do jogo: a página informa onde ele está e se a calibração ainda vale.

A página envia, a cada 700 ms, a posição e o tamanho do jogo em pixels físicos e se ele
está visível. Com isso:
- se a página rolou ou a janela mudou de lugar, a área de captura acompanha o jogo;
- se o tamanho mudou (janela redimensionada ou zoom), o bot tenta se ajustar sozinho;
- se o jogo saiu da área visível, o bot espera; se a página deixou de responder, o bot para.
"""
import time

TOLERANCIA_TAMANHO = 4      # pixels de folga no tamanho do jogo
VALIDADE_HEARTBEAT = 3.0    # segundos sem notícia da página antes de o bot parar

MENSAGENS = {
    "sem_calibracao": "Calibre a área do jogo antes de ligar o bot.",
    "sem_janela": "A página não está informando a posição do jogo. Deixe a página aberta e tente de novo.",
    "fora_da_tela": "O jogo saiu da área visível da página. Role a página até ele aparecer inteiro.",
    "tamanho": "O tamanho do jogo mudou (janela ou zoom) e não consegui ajustar sozinho. Pause o jogo e calibre de novo.",
    "referencia": "A imagem do jogo mudou e não consegui ajustar sozinho. Pause o jogo e calibre de novo.",
    "sem_foco": "O jogo não está em primeiro plano. Clique na página do jogo para o bot continuar.",
    "manual": "Bot desligado.",
    "erro": "O bot parou por um erro.",
}


class JanelaMudou(Exception):
    """Interrompe o bot com um motivo que a página entende."""

    def __init__(self, motivo: str):
        self.motivo = motivo
        super().__init__(MENSAGENS.get(motivo, motivo))

    @property
    def mensagem(self) -> str:
        return MENSAGENS.get(self.motivo, str(self))


def estado_janela(calibracao, janela, agora=None) -> str:
    if calibracao is None:
        return "sem_calibracao"
    if janela is None:
        return "sem_janela"
    agora = time.monotonic() if agora is None else agora
    if agora - janela.get("recebido_em", 0.0) > VALIDADE_HEARTBEAT:
        return "sem_janela"
    if not janela.get("visivel", True):
        return "fora_da_tela"
    tamanho = calibracao["tamanho"]
    if abs(janela["w"] - tamanho["w"]) > TOLERANCIA_TAMANHO or abs(janela["h"] - tamanho["h"]) > TOLERANCIA_TAMANHO:
        return "tamanho"
    return "ok"


def calibracao_na_janela(calibracao, janela, agora=None):
    """Área de captura deslocada pela posição atual do jogo; None se o estado não for 'ok'."""
    if estado_janela(calibracao, janela, agora) != "ok":
        return None
    dx = janela["x"] - calibracao["origem"]["x"]
    dy = janela["y"] - calibracao["origem"]["y"]
    return {**calibracao, "x": calibracao["x"] + dx, "y": calibracao["y"] + dy}


def exigir_area(calibracao, janela, agora=None) -> dict:
    """Como calibracao_na_janela, mas lança JanelaMudou com o motivo certo."""
    area = calibracao_na_janela(calibracao, janela, agora)
    if area is None:
        raise JanelaMudou(estado_janela(calibracao, janela, agora))
    return area
