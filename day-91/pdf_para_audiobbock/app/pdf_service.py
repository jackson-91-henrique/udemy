"""Extração e preparação do texto de arquivos PDF."""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass

from pypdf import PdfReader

log = logging.getLogger(__name__)

SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?…])\s+")


class PdfExtractionError(RuntimeError):
    """O PDF não pôde ser lido ou não possui texto utilizável."""


@dataclass(frozen=True)
class ExtractedText:
    text: str
    pages_total: int
    pages_used: int


def extract_text(pdf_path, start_page: int | None = None, end_page: int | None = None) -> ExtractedText:
    """Lê o PDF (ou apenas um intervalo de páginas) e devolve o texto limpo."""
    try:
        reader = PdfReader(str(pdf_path))
        if reader.is_encrypted and not reader.decrypt(""):
            raise PdfExtractionError("O PDF está protegido por senha.")
        total = len(reader.pages)
    except PdfExtractionError:
        raise
    except Exception as exc:  # pypdf lança exceções diferentes para arquivos corrompidos
        raise PdfExtractionError("Não foi possível ler este PDF. Ele pode estar corrompido.") from exc

    if total == 0:
        raise PdfExtractionError("O PDF não possui páginas.")

    first = start_page or 1
    last = min(end_page or total, total)
    if first > total:
        raise PdfExtractionError(f"O PDF tem apenas {total} página(s).")
    if first > last:
        raise PdfExtractionError("O intervalo de páginas é inválido.")

    pieces = []
    for number in range(first, last + 1):
        try:
            pieces.append(reader.pages[number - 1].extract_text() or "")
        except Exception:  # uma página danificada não deve derrubar o livro inteiro
            log.warning("Página %s ignorada: não foi possível extrair o texto.", number)

    text = clean_text("\n\n".join(pieces))
    if not text:
        raise PdfExtractionError(
            "Não encontramos texto selecionável neste PDF. Se ele for uma digitalização "
            "(imagem), aplique OCR antes de converter."
        )
    return ExtractedText(text=text, pages_total=total, pages_used=last - first + 1)


def clean_text(raw: str) -> str:
    """Remove ruídos comuns de PDF e junta as quebras de linha dentro de cada parágrafo."""
    text = raw.replace("\r\n", "\n").replace("\x00", " ")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # palavra partida com hífen no fim da linha
    paragraphs = []
    for block in re.split(r"\n\s*\n", text):
        line = re.sub(r"\s*\n\s*", " ", block)
        line = re.sub(r"[ \t]{2,}", " ", line).strip()
        if line:
            paragraphs.append(line)
    return "\n\n".join(paragraphs)


def split_into_chunks(text: str, max_chars: int = 1800) -> list[str]:
    """Divide o texto em blocos de até max_chars, sempre que possível entre frases."""
    chunks: list[str] = []
    current = ""
    for sentence in _iter_sentences(text, max_chars):
        candidate = f"{current} {sentence}" if current else sentence
        if len(candidate) <= max_chars:
            current = candidate
        else:
            chunks.append(current)
            current = sentence
    if current:
        chunks.append(current)
    return chunks


def _iter_sentences(text: str, max_chars: int):
    for paragraph in text.split("\n\n"):
        for sentence in SENTENCE_BOUNDARY.split(paragraph):
            sentence = sentence.strip()
            while len(sentence) > max_chars:  # frase longa demais: corta na última palavra possível
                cut = sentence.rfind(" ", 0, max_chars)
                cut = cut if cut > 0 else max_chars
                yield sentence[:cut].strip()
                sentence = sentence[cut:].strip()
            if sentence:
                yield sentence
