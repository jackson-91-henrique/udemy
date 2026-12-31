"""API REST em JSON, montada em /api."""
from flask import Blueprint, jsonify, request

from app.db import get_db

api_bp = Blueprint("api", __name__)

TOP_LIMIT = 10
MAX_SCORE = 10_000_000
DEFAULT_NAME = "Anônimo"


@api_bp.get("/health")
def health():
    return jsonify(status="ok")


@api_bp.get("/scores")
def list_scores():
    rows = get_db().execute(
        "SELECT player, score, created_at FROM scores "
        "ORDER BY score DESC, id ASC LIMIT ?",
        (TOP_LIMIT,),
    ).fetchall()
    return jsonify([dict(row) for row in rows])


@api_bp.post("/scores")
def create_score():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Envie um JSON válido."), 400

    try:
        score = int(data.get("score"))
    except (TypeError, ValueError):
        return jsonify(error="Pontuação inválida."), 400
    if not 0 <= score <= MAX_SCORE:
        return jsonify(error="Pontuação fora do intervalo permitido."), 400

    player = str(data.get("player") or DEFAULT_NAME).strip()[:20] or DEFAULT_NAME

    db = get_db()
    cursor = db.execute("INSERT INTO scores (player, score) VALUES (?, ?)", (player, score))
    db.commit()
    return jsonify(id=cursor.lastrowid, player=player, score=score), 201
