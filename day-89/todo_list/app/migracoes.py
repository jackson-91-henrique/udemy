"""Ajustes automáticos do banco de dados já existente.

O db.create_all() cria tabelas que não existem, mas não altera tabelas antigas.
Este módulo adiciona colunas novas sem apagar nenhuma lista salva.
Pode rodar várias vezes: se a coluna já existir, nada acontece.
"""
from sqlalchemy import inspect, text

from app.extensions import db


def aplicar_migracoes() -> list[str]:
    """Aplica os ajustes pendentes e devolve a lista do que foi alterado."""
    aplicadas: list[str] = []
    inspetor = inspect(db.engine)
    if "listas" not in inspetor.get_table_names():
        return aplicadas

    colunas = {coluna["name"] for coluna in inspetor.get_columns("listas")}
    if "publica" not in colunas:
        with db.engine.begin() as conexao:
            conexao.execute(text("ALTER TABLE listas ADD COLUMN publica BOOLEAN NOT NULL DEFAULT 0"))
            conexao.execute(text("CREATE INDEX IF NOT EXISTS ix_listas_publica ON listas (publica)"))
        aplicadas.append("listas.publica")
    return aplicadas
