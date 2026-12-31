"""Formatação no padrão brasileiro (1.234,5) para os templates."""
from __future__ import annotations

_TROCA = str.maketrans({",": ".", ".": ","})


def numero(valor, casas: int = 0) -> str:
    if valor is None:
        return "—"
    return f"{valor:,.{casas}f}".translate(_TROCA)


def percentual(valor, casas: int = 1) -> str:
    if valor is None:
        return "—"
    return f"{numero(valor, casas)}%"
