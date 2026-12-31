"""Gravação e leitura dos arquivos CSV em instance/exports/."""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from app.scraper import CSV_FIELDS, Book
from config import EXPORT_DIR


def pasta_exportacoes() -> Path:
    """Pasta onde os CSVs são gravados. Lida em tempo de execução (facilita testes)."""
    return EXPORT_DIR


def _pasta(directory) -> Path:
    return Path(directory) if directory else pasta_exportacoes()


def save_books_csv(livros: list[Book], directory=None) -> Path:
    """Grava os livros em um CSV com data e hora no nome e devolve o caminho."""
    pasta = _pasta(directory)
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / f"livros_{datetime.now():%Y%m%d_%H%M%S}.csv"
    # utf-8-sig grava o BOM, para o Excel reconhecer os acentos.
    with caminho.open("w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=CSV_FIELDS)
        escritor.writeheader()
        escritor.writerows(livro.to_row() for livro in livros)
    return caminho


def list_exports(directory=None) -> list[Path]:
    """Lista os CSVs gerados, do mais recente para o mais antigo."""
    pasta = _pasta(directory)
    if not pasta.exists():
        return []
    return sorted(pasta.glob("livros_*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)


def latest_export(directory=None) -> Path | None:
    arquivos = list_exports(directory)
    return arquivos[0] if arquivos else None


def load_books(caminho) -> list[dict]:
    """Lê um CSV e converte os campos numéricos para float e int."""
    livros = []
    with Path(caminho).open(newline="", encoding="utf-8-sig") as arquivo:
        for linha in csv.DictReader(arquivo):
            linha["preco_libras"] = float(linha["preco_libras"])
            linha["avaliacao_estrelas"] = int(linha["avaliacao_estrelas"])
            livros.append(linha)
    return livros


def load_latest_books(directory=None) -> tuple[Path | None, list[dict]]:
    """Devolve o CSV mais recente e seus livros. Sem arquivo, devolve (None, [])."""
    arquivo = latest_export(directory)
    if arquivo is None:
        return None, []
    return arquivo, load_books(arquivo)


def describe_exports(directory=None) -> list[dict]:
    """Resumo dos CSVs (nome, data e tamanho) para as telas e a API."""
    itens = []
    for caminho in list_exports(directory):
        info = caminho.stat()
        itens.append(
            {
                "nome": caminho.name,
                "criado_em": datetime.fromtimestamp(info.st_mtime).strftime("%d/%m/%Y %H:%M"),
                "tamanho_kb": round(info.st_size / 1024, 1),
            }
        )
    return itens
