"""Pipeline completo (PDF -> texto -> blocos -> MP3) com um provedor falso, sem acesso à internet."""
import io

import pytest

from app import audio_processing, conversion_service, tts_service
from tests.helpers import build_pdf


class RecordingProvider:
    def __init__(self, native_controls: bool, calls: list):
        self.native_controls = native_controls
        self.calls = calls

    def synthesize(self, text, voice, speed, volume_factor):
        self.calls.append({"speed": speed, "volume": round(volume_factor, 2)})
        return b"\xff\xfbAUDIO" + text.encode("utf-8")[:40]


@pytest.fixture
def provider_calls():
    return []


@pytest.fixture
def use_provider(monkeypatch, provider_calls):
    def install(native_controls: bool = True):
        provider = RecordingProvider(native_controls, provider_calls)
        monkeypatch.setattr(tts_service, "get_provider", lambda voice, config: provider)

    return install


def submit(client, pdf: bytes, **form):
    data = {
        "file": (io.BytesIO(pdf), "livro.pdf"),
        "voice_id": "gtts-pt-br",
        "speed": "1.0",
        "volume": "100",
        "title": "Meu livro",
    }
    data.update(form)
    response = client.post("/api/v1/conversions", data=data, content_type="multipart/form-data")
    assert response.status_code == 202
    return response.get_json()


def read(client, conversion_id):
    return client.get(f"/api/v1/conversions/{conversion_id}").get_json()


def test_pipeline_generates_playable_audio(flask_app, client, use_provider, provider_calls):
    use_provider(native_controls=True)
    created = submit(client, build_pdf(["Frase um. Frase dois.", "Pagina dois."]))

    conversion_service.run_pipeline(flask_app.config, created["id"])

    record = read(client, created["id"])
    assert record["status"] == "completed"
    assert record["progress"] == 100
    assert record["pages_total"] == 2
    audio = client.get(record["audio_url"])
    assert audio.status_code == 200
    assert audio.mimetype == "audio/mpeg"
    assert provider_calls


def test_speed_and_volume_go_to_native_provider(flask_app, client, use_provider, provider_calls):
    use_provider(native_controls=True)
    created = submit(client, build_pdf(["Texto para ajustar."]), speed="1.5", volume="80")

    conversion_service.run_pipeline(flask_app.config, created["id"])

    assert provider_calls
    assert all(call == {"speed": 1.5, "volume": 0.8} for call in provider_calls)


def test_missing_ffmpeg_keeps_audio_and_explains(flask_app, client, use_provider, monkeypatch):
    use_provider(native_controls=False)
    monkeypatch.setattr(audio_processing, "find_ffmpeg", lambda *_args: None)
    created = submit(client, build_pdf(["Texto para ajustar."]), speed="1.5")

    conversion_service.run_pipeline(flask_app.config, created["id"])

    record = read(client, created["id"])
    assert record["status"] == "completed"
    assert "ffmpeg" in record["message"]


def test_pdf_without_text_fails_with_clear_message(flask_app, client, use_provider):
    use_provider()
    created = submit(client, build_pdf([""]))

    conversion_service.run_pipeline(flask_app.config, created["id"])

    record = read(client, created["id"])
    assert record["status"] == "failed"
    assert "texto selecionável" in record["message"]
    assert record["audio_url"] is None


def test_pdf_is_removed_after_processing(flask_app, client, use_provider):
    use_provider()
    created = submit(client, build_pdf(["Texto."]))
    pdf_path = flask_app.config["UPLOAD_DIR"] / f"{created['id']}.pdf"
    assert pdf_path.exists()

    conversion_service.run_pipeline(flask_app.config, created["id"])

    assert not pdf_path.exists()


def test_found_ffmpeg_is_used_for_speed_and_volume(flask_app, client, use_provider, monkeypatch):
    use_provider(native_controls=False)
    used = {}

    def fake_find(_configured):
        return "C:/ffmpeg/bin/ffmpeg.exe"

    def fake_apply(source, destination, speed, volume_factor, ffmpeg_bin):
        used.update(speed=speed, volume=volume_factor, binary=ffmpeg_bin)
        destination.write_bytes(source.read_bytes())
        return destination

    monkeypatch.setattr(audio_processing, "find_ffmpeg", fake_find)
    monkeypatch.setattr(audio_processing, "apply_speed_and_volume", fake_apply)
    created = submit(client, build_pdf(["Texto para ajustar."]), speed="1.5", volume="80")

    conversion_service.run_pipeline(flask_app.config, created["id"])

    record = read(client, created["id"])
    assert record["status"] == "completed"
    assert record["message"] is None
    assert used == {"speed": 1.5, "volume": 0.8, "binary": "C:/ffmpeg/bin/ffmpeg.exe"}
