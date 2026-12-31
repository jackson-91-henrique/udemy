"""Persistência em SQLite (arquivo instance/audiobook.db).

Os nomes de colunas usados nas consultas vêm sempre do próprio código,
nunca da entrada do usuário, por isso a montagem dinâmica do SQL é segura.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversions (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    original_filename TEXT,
    voice_id TEXT NOT NULL,
    speed REAL NOT NULL,
    volume INTEGER NOT NULL,
    start_page INTEGER,
    end_page INTEGER,
    status TEXT NOT NULL,
    stage TEXT,
    progress INTEGER NOT NULL DEFAULT 0,
    message TEXT,
    audio_path TEXT,
    audio_size INTEGER,
    pages_total INTEGER,
    chunks_total INTEGER,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(db_path) -> sqlite3.Connection:
    connection = sqlite3.connect(str(db_path), timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def init_db(db_path) -> None:
    with closing(connect(db_path)) as connection:
        connection.executescript(SCHEMA)
        connection.commit()


def create_record(db_path, record: dict) -> None:
    now = _now()
    data = {**record, "created_at": now, "updated_at": now}
    columns = ", ".join(data)
    placeholders = ", ".join("?" for _ in data)
    with closing(connect(db_path)) as connection:
        connection.execute(
            f"INSERT INTO conversions ({columns}) VALUES ({placeholders})",
            tuple(data.values()),
        )
        connection.commit()


def update_record(db_path, conversion_id: str, **fields) -> None:
    fields["updated_at"] = _now()
    assignments = ", ".join(f"{column} = ?" for column in fields)
    with closing(connect(db_path)) as connection:
        connection.execute(
            f"UPDATE conversions SET {assignments} WHERE id = ?",
            (*fields.values(), conversion_id),
        )
        connection.commit()


def get_record(db_path, conversion_id: str) -> dict | None:
    with closing(connect(db_path)) as connection:
        row = connection.execute(
            "SELECT * FROM conversions WHERE id = ?", (conversion_id,)
        ).fetchone()
    return dict(row) if row else None


def list_records(db_path) -> list[dict]:
    with closing(connect(db_path)) as connection:
        rows = connection.execute(
            "SELECT * FROM conversions ORDER BY created_at DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def delete_record(db_path, conversion_id: str) -> bool:
    with closing(connect(db_path)) as connection:
        cursor = connection.execute("DELETE FROM conversions WHERE id = ?", (conversion_id,))
        connection.commit()
        return cursor.rowcount > 0
