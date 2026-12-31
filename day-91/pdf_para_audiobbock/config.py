"""Configurações centrais do PDF para Audiobook.

Valores sensíveis (chaves de API, caminhos do ffmpeg, porta) vêm do arquivo .env.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    APP_NAME = "PDF para Audiobook"
    VERSION = "1.0.0"
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-troque-esta-chave")

    INSTANCE_DIR = BASE_DIR / "instance"
    UPLOAD_DIR = INSTANCE_DIR / "uploads"
    AUDIO_DIR = INSTANCE_DIR / "audio"
    DATABASE_PATH = INSTANCE_DIR / "audiobook.db"

    MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "25"))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * 1024 * 1024

    GOOGLE_TTS_API_KEY = os.getenv("GOOGLE_TTS_API_KEY", "").strip()
    FFMPEG_PATH = os.getenv("FFMPEG_PATH", "ffmpeg").strip() or "ffmpeg"

    CHUNK_MAX_CHARS = 1800  # tamanho máximo de cada bloco enviado ao serviço de voz

    SPEED_MIN = 0.5
    SPEED_MAX = 2.0
    VOLUME_MIN = 50
    VOLUME_MAX = 150
