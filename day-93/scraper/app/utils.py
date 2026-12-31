"""Funções auxiliares usadas pela API, pelo site e pelo scraper."""
from __future__ import annotations


def to_int(valor, padrao: int, minimo: int | None = None, maximo: int | None = None) -> int:
    """Converte um valor em inteiro, com valor padrão e limites opcionais."""
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        numero = padrao
    if minimo is not None:
        numero = max(numero, minimo)
    if maximo is not None:
        numero = min(numero, maximo)
    return numero


def formatar_decimal(valor, casas: int = 2) -> str:
    """Formata um número no padrão brasileiro: 51.77 vira 51,77."""
    return f"{float(valor):.{casas}f}".replace(".", ",")
