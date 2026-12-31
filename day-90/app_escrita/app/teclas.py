"""Decide quais teclas contam como escrita (e reiniciam a contagem)."""

from __future__ import annotations

# Teclas sem caractere visível que, mesmo assim, alteram o texto.
TECLAS_DE_EDICAO = frozenset({"BackSpace", "Delete", "Return", "KP_Enter", "Tab"})


def eh_tecla_de_escrita(keysym: str, caractere: str) -> bool:
    """True para letras, números, pontuação, espaço, Enter, Tab e Backspace.

    False para Shift, Ctrl, Alt, setas, Esc, F1-F12 e combinações como
    Ctrl+S, que não mudam o texto.
    """
    if keysym in TECLAS_DE_EDICAO:
        return True
    if not caractere:
        return False
    return caractere.isprintable()
