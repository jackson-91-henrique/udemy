"""Captura da área do jogo na tela, usando Pillow (ImageGrab)."""
from PIL import Image, ImageGrab


def capturar(calibracao: dict, colorido: bool = False) -> Image.Image:
    x, y = calibracao["x"], calibracao["y"]
    caixa = (x, y, x + calibracao["largura"], y + calibracao["altura"])
    imagem = ImageGrab.grab(bbox=caixa, all_screens=True)
    return imagem if colorido else imagem.convert("L")
