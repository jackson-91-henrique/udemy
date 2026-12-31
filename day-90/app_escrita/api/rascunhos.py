"""Salvamento de rascunhos em instance/rascunhos (pasta fora do Git)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Optional

from app import config


def salvar_rascunho(
    texto: str,
    pasta: Optional[Path] = None,
    agora: Optional[datetime] = None,
) -> Path:
    """Grava o texto em um arquivo .txt e devolve o caminho criado."""
    if not texto.strip():
        raise ValueError("Não há texto para salvar.")

    destino = Path(pasta) if pasta else config.RASCUNHOS_DIR
    destino.mkdir(parents=True, exist_ok=True)

    momento = agora or datetime.now()
    base = f"rascunho_{momento:%Y%m%d_%H%M%S}"
    arquivo = destino / f"{base}.txt"
    contador = 2
    while arquivo.exists():  # não sobrescreve se salvar duas vezes no mesmo segundo
        arquivo = destino / f"{base}_{contador}.txt"
        contador += 1

    arquivo.write_text(texto, encoding="utf-8")
    return arquivo


def listar_rascunhos(pasta: Optional[Path] = None) -> list[Path]:
    """Lista os rascunhos salvos, do mais antigo para o mais recente."""
    destino = Path(pasta) if pasta else config.RASCUNHOS_DIR
    if not destino.exists():
        return []
    return sorted(destino.glob("rascunho_*.txt"))
