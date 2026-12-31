"""Teclado do bot: o único ponto que aperta teclas no computador."""
import time


def apertar_espaco(atraso: float = 0.2) -> None:
    """Aperta a barra de espaço no que estiver com o foco (o jogo, quando a página deu o foco)."""
    import pyautogui

    time.sleep(atraso)
    pyautogui.press("space")
