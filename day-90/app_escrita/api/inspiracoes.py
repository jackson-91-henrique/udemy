"""Inspirações para vencer o bloqueio criativo.

As frases ficam em templates/inspiracoes.json, para você editar a lista
sem mexer no código.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Optional

from app import config


def carregar_inspiracoes(arquivo: Optional[Path] = None) -> list[str]:
    """Lê a lista de frases do arquivo JSON."""
    caminho = Path(arquivo) if arquivo else config.INSPIRACOES_JSON
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    frases = [str(item).strip() for item in dados.get("inspiracoes", [])]
    frases = [frase for frase in frases if frase]
    if not frases:
        raise ValueError(f"Nenhuma inspiração válida em {caminho.name}.")
    return frases


def obter_inspiracao(
    anterior: Optional[str] = None,
    arquivo: Optional[Path] = None,
    gerador: Optional[random.Random] = None,
) -> str:
    """Escolhe uma frase, evitando repetir a anterior sempre que possível."""
    frases = carregar_inspiracoes(arquivo)
    opcoes = [frase for frase in frases if frase != anterior] or frases
    return (gerador or random).choice(opcoes)
