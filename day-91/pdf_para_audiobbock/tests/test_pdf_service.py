import pytest

from app import pdf_service
from app.pdf_service import PdfExtractionError
from tests.helpers import build_pdf


@pytest.fixture
def book(tmp_path):
    path = tmp_path / "livro.pdf"
    path.write_bytes(build_pdf(["Primeira pagina do livro.", "Segunda pagina com mais texto."]))
    return path


def test_extracts_every_page(book):
    result = pdf_service.extract_text(book)
    assert "Primeira" in result.text and "Segunda" in result.text
    assert result.pages_total == 2
    assert result.pages_used == 2


def test_respects_page_range(book):
    result = pdf_service.extract_text(book, start_page=2, end_page=2)
    assert "Segunda" in result.text
    assert "Primeira" not in result.text
    assert result.pages_used == 1


def test_rejects_page_beyond_document(book):
    with pytest.raises(PdfExtractionError, match="apenas 2"):
        pdf_service.extract_text(book, start_page=5)


def test_rejects_reversed_range(book):
    with pytest.raises(PdfExtractionError, match="intervalo"):
        pdf_service.extract_text(book, start_page=2, end_page=1)


def test_corrupted_file_raises_friendly_error(tmp_path):
    path = tmp_path / "ruim.pdf"
    path.write_bytes(b"isto nao e um pdf")
    with pytest.raises(PdfExtractionError, match="corrompido"):
        pdf_service.extract_text(path)


def test_pdf_without_text_explains_ocr(tmp_path):
    path = tmp_path / "vazio.pdf"
    path.write_bytes(build_pdf([""]))
    with pytest.raises(PdfExtractionError, match="texto selecionável"):
        pdf_service.extract_text(path)


def test_clean_text_joins_broken_lines():
    raw = "Esta é uma frase\nquebrada no meio.\n\nNovo parágrafo."
    assert pdf_service.clean_text(raw) == "Esta é uma frase quebrada no meio.\n\nNovo parágrafo."


def test_clean_text_repairs_hyphenated_words():
    assert pdf_service.clean_text("A bio-\nlogia é longa.") == "A biologia é longa."


def test_chunks_respect_the_limit_and_keep_every_word():
    text = " ".join(["palavra"] * 500)
    chunks = pdf_service.split_into_chunks(text, max_chars=300)
    assert all(len(chunk) <= 300 for chunk in chunks)
    assert " ".join(chunks).split() == text.split()


def test_chunks_prefer_sentence_boundaries():
    chunks = pdf_service.split_into_chunks("Frase um. Frase dois! Frase três?", max_chars=15)
    assert chunks == ["Frase um.", "Frase dois!", "Frase três?"]
