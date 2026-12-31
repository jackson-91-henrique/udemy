"""Ajustes de tela para o Windows: o bot precisa ler pixels reais, sem escala de DPI."""
import sys


def ativar_dpi() -> None:
    """Faz o Python enxergar a tela na mesma escala física que o navegador usa.

    Sem isso, com 125% ou 150% de escala do Windows, a captura não bate com as
    coordenadas que o navegador informa nos cliques da calibração.
    """
    if sys.platform != "win32":
        return
    import ctypes

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # por monitor
    except (AttributeError, OSError):
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            pass
