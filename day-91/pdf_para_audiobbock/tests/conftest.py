"""Fixtures compartilhadas pelos testes. Cada teste usa uma pasta temporária própria."""
import pytest

from app import create_app
from config import Config


@pytest.fixture
def flask_app(tmp_path, monkeypatch):
    class SettingsForTests(Config):
        TESTING = True
        UPLOAD_DIR = tmp_path / "uploads"
        AUDIO_DIR = tmp_path / "audio"
        DATABASE_PATH = tmp_path / "test.db"
        GOOGLE_TTS_API_KEY = ""

    # Nos testes da API a conversão não inicia thread real, então não há chamadas de rede.
    monkeypatch.setattr("app.conversion_service.start_background", lambda *args, **kwargs: None)
    return create_app(SettingsForTests)


@pytest.fixture
def client(flask_app):
    return flask_app.test_client()
