"""Ponto de entrada da interface desktop."""

import tkinter as tk

from app.janela import JanelaEscrita


def main() -> None:
    raiz = tk.Tk()
    JanelaEscrita(raiz)
    raiz.mainloop()
