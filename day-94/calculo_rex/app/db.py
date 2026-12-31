"""Banco SQLite (instance/rex.db) com o histórico de partidas."""
import sqlite3
from contextlib import contextmanager

from .config import DB_PATH

ESQUEMA = """
CREATE TABLE IF NOT EXISTS partidas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    iniciada_em TEXT NOT NULL,
    duracao_s REAL NOT NULL,
    saltos INTEGER NOT NULL DEFAULT 0,
    abaixadas INTEGER NOT NULL DEFAULT 0
);
"""


@contextmanager
def conexao():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def iniciar_banco() -> None:
    with conexao() as con:
        con.executescript(ESQUEMA)


def salvar_partida(iniciada_em: str, duracao_s: float, saltos: int, abaixadas: int) -> int:
    with conexao() as con:
        cursor = con.execute(
            "INSERT INTO partidas (iniciada_em, duracao_s, saltos, abaixadas) VALUES (?, ?, ?, ?)",
            (iniciada_em, round(duracao_s, 2), saltos, abaixadas),
        )
        return cursor.lastrowid


def listar_partidas(limite: int = 100) -> list[dict]:
    with conexao() as con:
        linhas = con.execute("SELECT * FROM partidas ORDER BY id DESC LIMIT ?", (limite,)).fetchall()
    return [dict(linha) for linha in linhas]


def estatisticas() -> dict:
    with conexao() as con:
        linha = con.execute(
            """SELECT COUNT(*) AS total,
                      COALESCE(MAX(duracao_s), 0) AS melhor,
                      COALESCE(AVG(duracao_s), 0) AS media,
                      COALESCE(MAX(saltos), 0) AS maximo_saltos
               FROM partidas"""
        ).fetchone()
    return {
        "total": linha["total"],
        "melhor_duracao": round(linha["melhor"], 1),
        "media_duracao": round(linha["media"], 1),
        "maximo_saltos": linha["maximo_saltos"],
    }


def limpar_partidas() -> None:
    with conexao() as con:
        con.execute("DELETE FROM partidas")
