"""Endpoints REST (JSON) da aplicação. Documentação completa em docs/API.md."""
from __future__ import annotations

import re
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request, send_file, url_for

from app import conversion_service, database, tts_service
from app.validators import ValidationError, is_pdf, parse_options

api_bp = Blueprint("api", __name__)

ACTIVE_STATUSES = ("queued", "processing")


def _db_path():
    return current_app.config["DATABASE_PATH"]


def _error(message: str, status: int):
    return jsonify(error=message), status


def _serialize(record: dict) -> dict:
    data = {key: value for key, value in record.items() if key != "audio_path"}
    data["audio_url"] = (
        url_for("api.download_audio", conversion_id=record["id"])
        if record["status"] == "completed"
        else None
    )
    return data


def _mp3_filename(title: str) -> str:
    cleaned = re.sub(r"[^\w\- ]+", "", title).strip()
    return f"{cleaned or 'audiobook'}.mp3"


@api_bp.get("/health")
def health():
    return jsonify(
        status="ok",
        app=current_app.config["APP_NAME"],
        version=current_app.config["VERSION"],
    )


@api_bp.get("/voices")
def list_voices():
    return jsonify(voices=tts_service.list_voices(current_app.config))


@api_bp.get("/conversions")
def list_conversions():
    records = database.list_records(_db_path())
    return jsonify(items=[_serialize(record) for record in records], total=len(records))


@api_bp.post("/conversions")
def create_conversion():
    uploaded = request.files.get("file")
    if uploaded is None or not uploaded.filename:
        return _error("Envie um arquivo PDF no campo 'file'.", 400)
    if not is_pdf(uploaded):
        return _error("O arquivo enviado não é um PDF válido.", 415)
    try:
        options = parse_options(request.form, current_app.config)
    except ValidationError as exc:
        return _error(str(exc), 422)

    record = conversion_service.create_conversion(current_app.config, uploaded, options)
    location = url_for("api.get_conversion", conversion_id=record["id"])
    return jsonify(_serialize(record)), 202, {"Location": location}


@api_bp.get("/conversions/<conversion_id>")
def get_conversion(conversion_id: str):
    record = database.get_record(_db_path(), conversion_id)
    if record is None:
        return _error("Conversão não encontrada.", 404)
    return jsonify(_serialize(record))


@api_bp.get("/conversions/<conversion_id>/audio")
def download_audio(conversion_id: str):
    record = database.get_record(_db_path(), conversion_id)
    if record is None:
        return _error("Conversão não encontrada.", 404)
    if record["status"] != "completed" or not record["audio_path"]:
        return _error("O áudio ainda não está pronto.", 409)

    path = Path(current_app.config["AUDIO_DIR"]) / record["audio_path"]
    if not path.is_file():
        return _error("Arquivo de áudio não encontrado.", 404)
    return send_file(
        path,
        mimetype="audio/mpeg",
        as_attachment=request.args.get("download") == "1",
        download_name=_mp3_filename(record["title"]),
        conditional=True,
    )


@api_bp.delete("/conversions/<conversion_id>")
def delete_conversion(conversion_id: str):
    record = database.get_record(_db_path(), conversion_id)
    if record is None:
        return _error("Conversão não encontrada.", 404)
    if record["status"] in ACTIVE_STATUSES:
        return _error("Aguarde a conversão terminar antes de excluí-la.", 409)
    conversion_service.delete_conversion(current_app.config, record)
    return "", 204
