import os
import sqlite3

from flask import current_app, g

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    senha_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS paletas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    cores TEXT NOT NULL UNIQUE,
    origem TEXT NOT NULL DEFAULT 'pronta',
    usuario_id INTEGER REFERENCES usuarios(id),
    criada_em TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS cores_salvas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hex TEXT NOT NULL UNIQUE,
    usuario_id INTEGER REFERENCES usuarios(id),
    criada_em TEXT DEFAULT CURRENT_TIMESTAMP
);
"""

PALETAS_PRONTAS = [
    ("Flat UI Clássica", ["#1abc9c", "#2ecc71", "#3498db", "#9b59b6", "#34495e"]),
    ("Pôr do Sol", ["#f1c40f", "#e67e22", "#e74c3c", "#c0392b", "#2c3e50"]),
    ("Oceano", ["#00b3b3", "#0984e3", "#74b9ff", "#dfe6e9", "#2d3436"]),
    ("Floresta", ["#27ae60", "#2ecc71", "#a3cb38", "#1e3799", "#0a3d62"]),
    ("Pastel", ["#ffeaa7", "#fab1a0", "#ff7675", "#a29bfe", "#81ecec"]),
    ("Neutros", ["#ecf0f1", "#bdc3c7", "#95a5a6", "#7f8c8d", "#2c3e50"]),
]


def get_db():
    if "db" not in g:
        os.makedirs(os.path.dirname(current_app.config["DATABASE"]), exist_ok=True)
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(ESQUEMA)
    for nome, cores in PALETAS_PRONTAS:
        db.execute(
            "INSERT OR IGNORE INTO paletas (nome, cores, origem) VALUES (?, ?, 'pronta')",
            (nome, ",".join(cores)),
        )
    db.commit()
