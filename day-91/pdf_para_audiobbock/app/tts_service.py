"""Catálogo de vozes e provedores de síntese de voz (Text-to-Speech).

Dois provedores:
- gtts: Google Translate TTS. Gratuito e sem chave. Velocidade e volume são
  aplicados depois, com o ffmpeg (ver audio_processing.py).
- google: Google Cloud Text-to-Speech (vozes Neural2). Exige GOOGLE_TTS_API_KEY.
  Velocidade e volume são enviados junto na requisição HTTP.
"""
from __future__ import annotations

import base64
import math
import time
from dataclasses import asdict, dataclass
from io import BytesIO
from typing import Optional

import requests
from gtts import gTTS
from gtts.tts import gTTSError

GOOGLE_TTS_URL = "https://texttospeech.googleapis.com/v1/text:synthesize"
DEFAULT_VOICE_ID = "gtts-pt-br"


class TTSError(RuntimeError):
    """Falha ao gerar áudio com um provedor de voz."""


@dataclass(frozen=True)
class Voice:
    id: str
    label: str
    provider: str  # "gtts" (gratuito) ou "google" (premium)
    language: str
    gender: str
    tld: Optional[str] = None  # sotaque no gTTS (domínio do Google Translate)
    google_name: Optional[str] = None  # nome da voz no Google Cloud


VOICES = (
    Voice("gtts-pt-br", "Português do Brasil", "gtts", "pt", "Neutra", tld="com.br"),
    Voice("gtts-pt-pt", "Português de Portugal", "gtts", "pt", "Neutra", tld="pt"),
    Voice("gtts-en-us", "Inglês americano", "gtts", "en", "Neutra", tld="com"),
    Voice("gtts-en-gb", "Inglês britânico", "gtts", "en", "Neutra", tld="co.uk"),
    Voice("gtts-es-es", "Espanhol da Espanha", "gtts", "es", "Neutra", tld="es"),
    Voice("google-pt-br-a", "Português do Brasil, voz feminina", "google", "pt-BR",
          "Feminina", google_name="pt-BR-Neural2-A"),
    Voice("google-pt-br-b", "Português do Brasil, voz masculina", "google", "pt-BR",
          "Masculina", google_name="pt-BR-Neural2-B"),
    Voice("google-pt-br-c", "Português do Brasil, segunda voz feminina", "google", "pt-BR",
          "Feminina", google_name="pt-BR-Neural2-C"),
    Voice("google-en-us-j", "Inglês americano, voz masculina", "google", "en-US",
          "Masculina", google_name="en-US-Neural2-J"),
)


class GTTSProvider:
    """Google Translate TTS: gratuito, sem chave de API."""

    native_controls = False  # velocidade e volume são aplicados depois, com ffmpeg

    def synthesize(self, text: str, voice: Voice, speed: float, volume_factor: float) -> bytes:
        buffer = BytesIO()
        try:
            gTTS(text=text, lang=voice.language, tld=voice.tld or "com", slow=False).write_to_fp(buffer)
        except (gTTSError, requests.RequestException) as exc:
            raise TTSError(f"Falha na conexão com o serviço gratuito de voz: {exc}") from exc
        return buffer.getvalue()


class GoogleCloudProvider:
    """Google Cloud Text-to-Speech via REST, com vozes Neural2 e controle nativo."""

    native_controls = True  # speakingRate e volumeGainDb vão na própria requisição

    def __init__(self, api_key: str, timeout: int = 60):
        self.api_key = api_key
        self.timeout = timeout

    def synthesize(self, text: str, voice: Voice, speed: float, volume_factor: float) -> bytes:
        payload = {
            "input": {"text": text},
            "voice": {"languageCode": voice.language, "name": voice.google_name},
            "audioConfig": {
                "audioEncoding": "MP3",
                "speakingRate": speed,
                "volumeGainDb": round(20 * math.log10(volume_factor), 2),
            },
        }
        try:
            response = requests.post(
                GOOGLE_TTS_URL, params={"key": self.api_key}, json=payload, timeout=self.timeout
            )
        except requests.RequestException as exc:
            raise TTSError(f"Falha de conexão com o Google Cloud: {exc}") from exc

        if response.status_code != 200:
            raise TTSError(f"O Google Cloud respondeu {response.status_code}: {_google_error(response)}")
        return base64.b64decode(response.json()["audioContent"])


def _google_error(response: requests.Response) -> str:
    try:
        return response.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        return response.text[:200]


def find_voice(voice_id: str) -> Voice:
    for voice in VOICES:
        if voice.id == voice_id:
            return voice
    raise ValueError(f"Voz desconhecida: {voice_id}")


def list_voices(config) -> list[dict]:
    """Lista as vozes para a API e para a interface, indicando as que estão disponíveis."""
    has_google_key = bool(config.get("GOOGLE_TTS_API_KEY"))
    return [
        {**asdict(voice), "available": voice.provider != "google" or has_google_key}
        for voice in VOICES
    ]


def get_provider(voice: Voice, config):
    if voice.provider == "google":
        return GoogleCloudProvider(api_key=config["GOOGLE_TTS_API_KEY"])
    return GTTSProvider()


def synthesize_with_retry(provider, text: str, voice: Voice, speed: float, volume_factor: float,
                          attempts: int = 3, base_delay: float = 2.0) -> bytes:
    """Tenta de novo quando o serviço de voz falha por instabilidade (espera crescente)."""
    for attempt in range(1, attempts + 1):
        try:
            return provider.synthesize(text, voice, speed, volume_factor)
        except TTSError:
            if attempt == attempts:
                raise
            time.sleep(base_delay * attempt)
    raise TTSError("Número de tentativas inválido.")  # nunca alcançado
