import os

import pytest

from sqlalchemy import select

from app import config, create_app
from app.extensions import db

CHAVES_TESTADAS = ("STRIPE_WEBHOOK_SECRET", "STRIPE_SECRET_KEY")


def _limpar_ambiente():
    for chave in CHAVES_TESTADAS:
        os.environ.pop(chave, None)


def test_env_com_bom_e_lido_corretamente(tmp_path, monkeypatch):
    (tmp_path / ".env").write_bytes("\ufeffSTRIPE_WEBHOOK_SECRET=whsec_bom\n".encode("utf-8"))
    monkeypatch.setattr(config, "BASE_DIR", tmp_path)
    _limpar_ambiente()
    try:
        config._carregar_env()
        assert os.environ.get("STRIPE_WEBHOOK_SECRET") == "whsec_bom"
    finally:
        _limpar_ambiente()


def test_env_em_ansi_com_acento_nao_quebra(tmp_path, monkeypatch):
    (tmp_path / ".env").write_bytes("# Configuração do Stripe\nSTRIPE_SECRET_KEY=sk_test_ansi\n".encode("cp1252"))
    monkeypatch.setattr(config, "BASE_DIR", tmp_path)
    _limpar_ambiente()
    try:
        config._carregar_env()
        assert os.environ.get("STRIPE_SECRET_KEY") == "sk_test_ansi"
    finally:
        _limpar_ambiente()


def test_sem_arquivo_env_nao_quebra(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "BASE_DIR", tmp_path)
    config._carregar_env()


def test_producao_exige_secret_key_propria(tmp_path):
    with pytest.raises(RuntimeError):
        create_app(
            {
                "APP_ENV": "producao",
                "SECRET_KEY": config.SECRET_KEY_PADRAO,
                "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'p.db').as_posix()}",
            }
        )


def test_producao_liga_cookie_seguro(tmp_path):
    app = create_app(
        {
            "APP_ENV": "producao",
            "SECRET_KEY": "uma-chave-propria-e-longa",
            "SITE_URL": "https://loja.exemplo.com",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'p.db').as_posix()}",
        }
    )
    try:
        assert app.config["SESSION_COOKIE_SECURE"] is True
    finally:
        with app.app_context():
            db.session.remove()
            db.engine.dispose()


def test_producao_nao_cria_o_catalogo_de_demonstracao(tmp_path):
    from sqlalchemy import func

    app = create_app(
        {
            "APP_ENV": "producao",
            "SECRET_KEY": "uma-chave-propria-e-longa",
            "SITE_URL": "https://loja.exemplo.com",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'p.db').as_posix()}",
        }
    )
    try:
        from app.models import Photo

        with app.app_context():
            assert db.session.scalar(select(func.count(Photo.id))) == 0
    finally:
        with app.app_context():
            db.session.remove()
            db.engine.dispose()
