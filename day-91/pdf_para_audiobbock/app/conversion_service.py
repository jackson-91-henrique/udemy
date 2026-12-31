"""Orquestra a conversão: salva o PDF, extrai o texto e gera o áudio em segundo plano.

As funções recebem o dicionário de configuração (app.config), e não o objeto da
aplicação. Assim a thread de segundo plano não depende do contexto do Flask.
"""
from __future__ import annotations

import logging
import shutil
import threading
import uuid
from pathlib import Path

from werkzeug.utils import secure_filename

from app import audio_processing, database, pdf_service, tts_service
from app.validators import ConversionOptions

log = logging.getLogger(__name__)

FFMPEG_MISSING_MESSAGE = (
    "O ffmpeg não foi encontrado, então o áudio ficou na velocidade e no volume normais. "
    "Instale o ffmpeg (veja a seção Solução de problemas do README) e converta de novo "
    "para aplicar esses ajustes."
)


def create_conversion(config, uploaded_file, options: ConversionOptions) -> dict:
    """Registra a conversão, salva o PDF e dispara o processamento em segundo plano."""
    conversion_id = uuid.uuid4().hex
    original_name = secure_filename(uploaded_file.filename or "") or "documento.pdf"
    pdf_path = Path(config["UPLOAD_DIR"]) / f"{conversion_id}.pdf"
    uploaded_file.save(pdf_path)

    database.create_record(
        config["DATABASE_PATH"],
        {
            "id": conversion_id,
            "title": options.title or Path(original_name).stem.replace("_", " ")[:120],
            "original_filename": original_name,
            "voice_id": options.voice_id,
            "speed": options.speed,
            "volume": options.volume,
            "start_page": options.start_page,
            "end_page": options.end_page,
            "status": "queued",
            "stage": "Na fila",
            "progress": 0,
        },
    )
    start_background(config, conversion_id)
    return database.get_record(config["DATABASE_PATH"], conversion_id)


def start_background(config, conversion_id: str) -> None:
    worker = threading.Thread(
        target=run_pipeline,
        args=(config, conversion_id),
        name=f"audiobook-{conversion_id[:8]}",
        daemon=True,
    )
    worker.start()


def run_pipeline(config, conversion_id: str) -> None:
    """Fluxo completo: PDF -> texto -> blocos -> áudio. Atualiza o banco a cada etapa."""
    db = config["DATABASE_PATH"]
    record = database.get_record(db, conversion_id)
    if record is None:
        return

    pdf_path = Path(config["UPLOAD_DIR"]) / f"{conversion_id}.pdf"
    work_dir = Path(config["AUDIO_DIR"]) / conversion_id
    parts_dir = work_dir / "partes"

    def progress(**fields):
        database.update_record(db, conversion_id, **fields)

    try:
        progress(status="processing", stage="Lendo o PDF", progress=5)
        extracted = pdf_service.extract_text(pdf_path, record["start_page"], record["end_page"])
        chunks = pdf_service.split_into_chunks(extracted.text, config["CHUNK_MAX_CHARS"])
        progress(pages_total=extracted.pages_total, chunks_total=len(chunks))

        voice = tts_service.find_voice(record["voice_id"])
        provider = tts_service.get_provider(voice, config)
        speed = record["speed"]
        volume_factor = record["volume"] / 100

        parts_dir.mkdir(parents=True, exist_ok=True)
        part_files = []
        for index, chunk in enumerate(chunks, start=1):
            progress(
                stage=f"Gerando áudio, bloco {index} de {len(chunks)}",
                progress=10 + int(80 * (index - 1) / len(chunks)),
            )
            audio = tts_service.synthesize_with_retry(provider, chunk, voice, speed, volume_factor)
            part = parts_dir / f"parte_{index:04d}.mp3"
            part.write_bytes(audio)
            part_files.append(part)

        progress(stage="Montando o audiobook", progress=92)
        merged = audio_processing.concat_mp3(part_files, work_dir / "merged.mp3")
        final = work_dir / "audiobook.mp3"

        needs_post_processing = not provider.native_controls and (speed != 1.0 or record["volume"] != 100)
        message = None
        if not needs_post_processing:
            merged.replace(final)
        else:
            ffmpeg_bin = audio_processing.find_ffmpeg(config["FFMPEG_PATH"])
            if ffmpeg_bin:
                progress(stage="Aplicando velocidade e volume", progress=96)
                audio_processing.apply_speed_and_volume(
                    merged, final, speed, volume_factor, ffmpeg_bin
                )
                _remove_file(merged)
            else:
                merged.replace(final)
                message = FFMPEG_MISSING_MESSAGE

        progress(
            status="completed",
            stage="Concluído",
            progress=100,
            message=message,
            audio_path=f"{conversion_id}/audiobook.mp3",
            audio_size=final.stat().st_size,
        )
        log.info("Conversão %s concluída com %s bloco(s).", conversion_id, len(chunks))
    except (pdf_service.PdfExtractionError, tts_service.TTSError, audio_processing.AudioProcessingError) as exc:
        log.warning("Conversão %s interrompida: %s", conversion_id, exc)
        progress(status="failed", stage="Falhou", message=str(exc))
    except Exception:  # captura geral de propósito: a thread não pode morrer em silêncio
        log.exception("Erro inesperado na conversão %s", conversion_id)
        progress(
            status="failed",
            stage="Falhou",
            message="Erro inesperado durante a conversão. Consulte o terminal para mais detalhes.",
        )
    finally:
        shutil.rmtree(parts_dir, ignore_errors=True)
        _remove_file(pdf_path)  # o PDF original não é guardado após o processamento


def delete_conversion(config, record: dict) -> None:
    shutil.rmtree(Path(config["AUDIO_DIR"]) / record["id"], ignore_errors=True)
    _remove_file(Path(config["UPLOAD_DIR"]) / f"{record['id']}.pdf")
    database.delete_record(config["DATABASE_PATH"], record["id"])


def _remove_file(path: Path) -> None:
    """Apaga um arquivo sem derrubar a conversão. No Windows, um arquivo aberto não pode ser apagado."""
    try:
        path.unlink(missing_ok=True)
    except OSError as exc:
        log.warning("Não foi possível apagar %s agora: %s", path, exc)
