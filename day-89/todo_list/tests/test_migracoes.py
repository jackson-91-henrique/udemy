"""Testes da migração que adiciona a coluna 'publica' sem apagar listas antigas."""
import sqlite3

from sqlalchemy import inspect

from app import create_app
from app.extensions import db
from app.migracoes import aplicar_migracoes
from app.models import Lista

ESQUEMA_ANTIGO = """
CREATE TABLE usuarios (
    id INTEGER NOT NULL PRIMARY KEY,
    nome VARCHAR(80) NOT NULL,
    email VARCHAR(120) NOT NULL,
    senha_hash VARCHAR(256) NOT NULL,
    criado_em DATETIME NOT NULL
);
CREATE UNIQUE INDEX ix_usuarios_email ON usuarios (email);
CREATE TABLE listas (
    id INTEGER NOT NULL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    usuario_id INTEGER NOT NULL REFERENCES usuarios (id)
);
CREATE INDEX ix_listas_usuario_id ON listas (usuario_id);
CREATE TABLE tarefas (
    id INTEGER NOT NULL PRIMARY KEY,
    texto VARCHAR(200) NOT NULL,
    concluida BOOLEAN NOT NULL,
    lista_id INTEGER NOT NULL REFERENCES listas (id)
);
CREATE INDEX ix_tarefas_lista_id ON tarefas (lista_id);
INSERT INTO usuarios VALUES (1, 'Ana Souza', 'ana@exemplo.com', 'hash-antigo', '2026-12-01 10:00:00');
INSERT INTO listas VALUES (1, 'Mercado da semana', 1);
INSERT INTO tarefas VALUES (1, 'Leite', 1, 1), (2, 'Pão', 0, 1);
"""


def test_banco_antigo_ganha_coluna_publica_sem_perder_listas(tmp_path):
    caminho = tmp_path / "antigo.db"
    conexao = sqlite3.connect(caminho)
    conexao.executescript(ESQUEMA_ANTIGO)
    conexao.commit()
    conexao.close()

    app = create_app("testing", {"SQLALCHEMY_DATABASE_URI": f"sqlite:///{caminho.as_posix()}"})
    with app.app_context():
        colunas = {coluna["name"] for coluna in inspect(db.engine).get_columns("listas")}
        assert "publica" in colunas

        lista = db.session.get(Lista, 1)
        assert lista is not None
        assert lista.nome == "Mercado da semana"
        assert lista.publica is False
        assert [tarefa.texto for tarefa in lista.tarefas] == ["Leite", "Pão"]

        # Já foi aplicada na criação da aplicação: rodar de novo não altera nada
        assert aplicar_migracoes() == []
        db.session.remove()
        db.engine.dispose()


def test_banco_novo_nao_precisa_de_migracao(app):
    with app.app_context():
        assert aplicar_migracoes() == []
