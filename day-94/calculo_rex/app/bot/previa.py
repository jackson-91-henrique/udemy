"""Prévia: uma captura da área do jogo com os obstáculos que o bot está lendo desenhados."""
import base64
import io

from .captura import capturar
from .parametros import Parametros
from .visao import ABAIXAR, PULAR, analisar, desenhar_obstaculos


def gerar_previa(calibracao: dict, params: Parametros | None = None) -> dict:
    p = params or Parametros()
    imagem = capturar(calibracao, colorido=True)
    obstaculos = analisar(imagem.convert("L"), p)
    buffer = io.BytesIO()
    desenhar_obstaculos(imagem, obstaculos, p).save(buffer, format="PNG")
    codificada = base64.b64encode(buffer.getvalue()).decode("ascii")
    tipos = {obstaculo.tipo(p) for obstaculo in obstaculos}
    return {
        "imagem": f"data:image/png;base64,{codificada}",
        "pular": PULAR in tipos,
        "abaixar": ABAIXAR in tipos,
    }
