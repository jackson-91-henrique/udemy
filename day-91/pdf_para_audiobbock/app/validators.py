"""Validação de PDFs e das opções enviadas pelo formulário ou pela API."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional

from app.tts_service import DEFAULT_VOICE_ID, find_voice

PDF_SIGNATURE = b"%PDF-"


class ValidationError(ValueError):
    """Entrada inválida. A mensagem é mostrada ao usuário."""


@dataclass(frozen=True)
class ConversionOptions:
    voice_id: str
    speed: float
    volume: int
    start_page: Optional[int]
    end_page: Optional[int]
    title: str


def is_pdf(uploaded) -> bool:
    """Confere a extensão e a assinatura real do conteúdo (%PDF-), não apenas o nome."""
    if not (uploaded.filename or "").lower().endswith(".pdf"):
        return False
    stream = uploaded.stream
    header = stream.read(len(PDF_SIGNATURE))
    stream.seek(0)
    return header == PDF_SIGNATURE


def parse_options(form: Mapping, config) -> ConversionOptions:
    voice_id = (form.get("voice_id") or DEFAULT_VOICE_ID).strip()
    try:
        voice = find_voice(voice_id)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    if voice.provider == "google" and not config.get("GOOGLE_TTS_API_KEY"):
        raise ValidationError("Esta voz premium exige a GOOGLE_TTS_API_KEY no arquivo .env.")

    speed = _number(form.get("speed", 1.0), "A velocidade", config["SPEED_MIN"], config["SPEED_MAX"])
    volume = _number(form.get("volume", 100), "O volume", config["VOLUME_MIN"], config["VOLUME_MAX"])
    start_page = _page(form.get("start_page"), "A página inicial")
    end_page = _page(form.get("end_page"), "A página final")
    if start_page and end_page and start_page > end_page:
        raise ValidationError("A página inicial não pode ser maior que a página final.")

    return ConversionOptions(
        voice_id=voice_id,
        speed=round(speed, 2),
        volume=round(volume),
        start_page=start_page,
        end_page=end_page,
        title=(form.get("title") or "").strip()[:120],
    )


def _number(value, label: str, low: float, high: float) -> float:
    try:
        number = float(str(value).replace(",", "."))
    except ValueError:
        raise ValidationError(f"{label} deve ser um número.") from None
    if not low <= number <= high:
        raise ValidationError(f"{label} deve ficar entre {low:g} e {high:g}.")
    return number


def _page(value, label: str) -> Optional[int]:
    if value in (None, ""):
        return None
    try:
        page = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{label} deve ser um número inteiro.") from None
    if page < 1:
        raise ValidationError(f"{label} deve ser maior que zero.")
    return page
