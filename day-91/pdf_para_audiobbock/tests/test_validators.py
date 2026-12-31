import io

import pytest
from werkzeug.datastructures import FileStorage, ImmutableMultiDict

from app.validators import ValidationError, is_pdf, parse_options

CONFIG = {
    "SPEED_MIN": 0.5,
    "SPEED_MAX": 2.0,
    "VOLUME_MIN": 50,
    "VOLUME_MAX": 150,
    "GOOGLE_TTS_API_KEY": "",
}


def upload(name: str, content: bytes) -> FileStorage:
    return FileStorage(stream=io.BytesIO(content), filename=name)


def test_is_pdf_accepts_real_pdf():
    assert is_pdf(upload("a.pdf", b"%PDF-1.4 conteudo"))


def test_is_pdf_rejects_text_renamed_to_pdf():
    assert not is_pdf(upload("a.pdf", b"texto simples"))


def test_is_pdf_rejects_wrong_extension():
    assert not is_pdf(upload("a.txt", b"%PDF-1.4"))


def test_is_pdf_leaves_stream_rewound():
    file = upload("a.pdf", b"%PDF-1.4 resto")
    is_pdf(file)
    assert file.stream.read(5) == b"%PDF-"


def test_defaults_are_applied():
    options = parse_options({}, CONFIG)
    assert options.voice_id == "gtts-pt-br"
    assert options.speed == 1.0
    assert options.volume == 100
    assert options.start_page is None and options.end_page is None


def test_custom_values_are_parsed():
    form = ImmutableMultiDict([
        ("voice_id", "gtts-en-us"),
        ("speed", "1,25"),
        ("volume", "120"),
        ("start_page", "2"),
        ("end_page", "5"),
        ("title", "  Meu livro  "),
    ])
    options = parse_options(form, CONFIG)
    assert options.voice_id == "gtts-en-us"
    assert options.speed == 1.25
    assert options.volume == 120
    assert (options.start_page, options.end_page) == (2, 5)
    assert options.title == "Meu livro"


@pytest.mark.parametrize("form", [
    {"speed": "3"},
    {"speed": "0.1"},
    {"speed": "abc"},
    {"volume": "300"},
    {"start_page": "0"},
    {"start_page": "x"},
    {"voice_id": "inexistente"},
    {"start_page": "5", "end_page": "2"},
])
def test_invalid_options_raise(form):
    with pytest.raises(ValidationError):
        parse_options(form, CONFIG)


def test_premium_voice_requires_api_key():
    with pytest.raises(ValidationError, match="GOOGLE_TTS_API_KEY"):
        parse_options({"voice_id": "google-pt-br-a"}, CONFIG)


def test_premium_voice_accepted_with_key():
    config = {**CONFIG, "GOOGLE_TTS_API_KEY": "chave-de-teste"}
    assert parse_options({"voice_id": "google-pt-br-a"}, config).voice_id == "google-pt-br-a"
