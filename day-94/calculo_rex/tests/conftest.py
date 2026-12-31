"""Fixtures: cada teste usa banco, calibração e referência temporários."""
import pytest


@pytest.fixture
def app_teste(tmp_path, monkeypatch):
    import app.bot.calibracao as calibracao
    import app.bot.referencia as referencia
    import app.db as banco

    monkeypatch.setattr(banco, "DB_PATH", tmp_path / "rex_teste.db")
    monkeypatch.setattr(calibracao, "CALIBRACAO_PATH", tmp_path / "calibracao_teste.json")
    monkeypatch.setattr(referencia, "REFERENCIA_PATH", tmp_path / "referencia_teste.png")

    from app import create_app

    app = create_app()
    app.config.update(TESTING=True)
    return app


@pytest.fixture
def cliente(app_teste):
    return app_teste.test_client()
