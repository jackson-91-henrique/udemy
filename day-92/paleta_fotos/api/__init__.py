import os
import re
import uuid

from flask import Blueprint, current_app, g, jsonify, request, url_for

from app.db import get_db
from app.services import (
    apagar_cores_salvas,
    apagar_paletas,
    cores_ja_salvas,
    extrair_cores,
    formatar_paleta,
    listar_cores,
    listar_paletas,
    remover_cores_da_paleta,
    salvar_cores,
    salvar_paleta,
)

bp = Blueprint("api", __name__, url_prefix="/api")
PADRAO_HEX = re.compile(r"#[0-9a-f]{6}")


def _cores_validas(valor):
    """Aceita de 1 a MAX_CORES cores HEX, sem repetição. Retorna None se algo estiver errado."""
    if not isinstance(valor, list) or not 1 <= len(valor) <= current_app.config["MAX_CORES"]:
        return None
    cores = []
    for item in valor:
        if not isinstance(item, str) or not PADRAO_HEX.fullmatch(item.lower()):
            return None
        if item.lower() not in cores:
            cores.append(item.lower())
    return cores


def _ids_validos(valor):
    if not isinstance(valor, list) or not 1 <= len(valor) <= 500:
        return None
    if not all(isinstance(i, int) and not isinstance(i, bool) for i in valor):
        return None
    return sorted(set(valor))


@bp.get("/paletas")
def paletas():
    return jsonify(listar_paletas(get_db()))


@bp.post("/paletas/salvar")
def salvar_conjunto():
    cores = _cores_validas((request.get_json(silent=True) or {}).get("cores"))
    if cores is None:
        return jsonify(erro="Envie uma lista de cores em HEX, como #1abc9c."), 400
    db = get_db()
    usuario_id = g.usuario["id"] if g.usuario else None
    paleta_id, nova = salvar_paleta(db, cores, usuario_id)
    linha = db.execute("SELECT id, nome, cores, origem FROM paletas WHERE id = ?", (paleta_id,)).fetchone()
    return jsonify(nova=nova, paleta=formatar_paleta(linha))


@bp.post("/paletas/apagar")
def apagar_conjuntos():
    ids = _ids_validos((request.get_json(silent=True) or {}).get("ids"))
    if ids is None:
        return jsonify(erro="Selecione pelo menos um conjunto."), 400
    return jsonify(apagadas=apagar_paletas(get_db(), ids))


@bp.post("/paletas/<int:paleta_id>/cores/apagar")
def apagar_cores_do_conjunto(paleta_id):
    cores = _cores_validas((request.get_json(silent=True) or {}).get("cores"))
    if cores is None:
        return jsonify(erro="Selecione pelo menos uma cor."), 400
    situacao, paleta = remover_cores_da_paleta(get_db(), paleta_id, cores)
    if situacao == "nao_encontrada":
        return jsonify(erro="Esse conjunto não existe ou não pode ser alterado."), 404
    if situacao == "duplicada":
        return jsonify(erro="Já existe outro conjunto com essas cores."), 409
    return jsonify(removida=situacao == "apagada", paleta=paleta)


@bp.get("/cores")
def cores():
    return jsonify(listar_cores(get_db()))


@bp.post("/cores/salvar")
def salvar_escolhidas():
    cores = _cores_validas((request.get_json(silent=True) or {}).get("cores"))
    if cores is None:
        return jsonify(erro="Escolha pelo menos uma cor em HEX, como #1abc9c."), 400
    usuario_id = g.usuario["id"] if g.usuario else None
    novas, ja_salvas = salvar_cores(get_db(), cores, usuario_id)
    return jsonify(novas=novas, ja_salvas=ja_salvas)


@bp.post("/cores/apagar")
def apagar_cores():
    cores = _cores_validas((request.get_json(silent=True) or {}).get("cores"))
    if cores is None:
        return jsonify(erro="Selecione pelo menos uma cor."), 400
    return jsonify(apagadas=apagar_cores_salvas(get_db(), cores))


@bp.post("/extrair")
def extrair():
    arquivo = request.files.get("imagem")
    if arquivo is None or arquivo.filename == "":
        return jsonify(erro="Envie uma imagem."), 400

    extensao = arquivo.filename.rsplit(".", 1)[-1].lower() if "." in arquivo.filename else ""
    if extensao not in current_app.config["ALLOWED_EXTENSIONS"]:
        return jsonify(erro="Formato não suportado. Use PNG, JPG, GIF, WEBP ou BMP."), 400

    try:
        tolerancia = min(100, max(5, int(request.form.get("tolerancia", 30))))
    except ValueError:
        tolerancia = 30

    pasta = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(pasta, exist_ok=True)
    nome_arquivo = f"{uuid.uuid4().hex}.{extensao}"
    caminho = os.path.join(pasta, nome_arquivo)
    arquivo.save(caminho)

    try:
        cores = extrair_cores(caminho, tolerancia, current_app.config["MAX_CORES"])
    except Exception:
        os.remove(caminho)
        return jsonify(erro="Não consegui ler essa imagem."), 400

    ja_salvas = cores_ja_salvas(get_db())
    return jsonify(
        cores=cores,
        salvas=[c for c in cores if c in ja_salvas],
        imagem_url=url_for("static", filename=f"fotos/{nome_arquivo}"),
    )
