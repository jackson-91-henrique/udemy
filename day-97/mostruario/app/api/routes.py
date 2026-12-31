"""API JSON do site. Usada pelo JavaScript para o carrinho sem recarregar a página."""
from flask import jsonify, request, url_for
from sqlalchemy import select

from ..cart import add_item, cart_count, cart_lines, remove_item
from ..extensions import db
from ..models import Photo, Place
from ..utils import format_brl
from . import api_bp


def foto_para_json(foto: Photo) -> dict:
    return {
        "id": foto.id,
        "titulo": foto.title,
        "slug": foto.slug,
        "descricao": foto.description,
        "lugar": foto.place.name,
        "lugar_slug": foto.place.slug,
        "preco_centavos": foto.price_cents,
        "preco": format_brl(foto.price_cents),
        "imagem": url_for("static", filename=foto.image),
        "destaque": foto.featured,
    }


def carrinho_para_json() -> dict:
    linhas, total = cart_lines()
    return {
        "itens": [
            {
                "foto_id": linha["photo"].id,
                "titulo": linha["photo"].title,
                "quantidade": linha["quantity"],
                "subtotal_centavos": linha["subtotal_cents"],
                "subtotal": format_brl(linha["subtotal_cents"]),
            }
            for linha in linhas
        ],
        "total_centavos": total,
        "total": format_brl(total),
        "quantidade_total": cart_count(),
    }


@api_bp.get("/lugares")
def listar_lugares():
    lugares = db.session.scalars(select(Place).order_by(Place.name)).all()
    return jsonify(
        [{"id": lugar.id, "nome": lugar.name, "slug": lugar.slug, "estado": lugar.state} for lugar in lugares]
    )


@api_bp.get("/fotos")
def listar_fotos():
    stmt = select(Photo).order_by(Photo.id)
    lugar = request.args.get("lugar")
    if lugar:
        stmt = stmt.join(Place).where(Place.slug == lugar)
    fotos = db.session.scalars(stmt).all()
    return jsonify([foto_para_json(foto) for foto in fotos])


@api_bp.get("/carrinho")
def obter_carrinho():
    return jsonify(carrinho_para_json())


@api_bp.post("/carrinho/itens")
def adicionar_item():
    dados = request.get_json(silent=True) or {}
    try:
        foto_id = int(dados.get("foto_id", 0))
        quantidade = int(dados.get("quantidade", 1))
    except (TypeError, ValueError):
        return jsonify(erro="Dados inválidos."), 400

    if quantidade < 1:
        return jsonify(erro="A quantidade mínima é 1."), 400

    foto = db.session.get(Photo, foto_id)
    if foto is None:
        return jsonify(erro="Foto não encontrada."), 404

    add_item(foto.id, quantidade)
    return jsonify(carrinho_para_json()), 201


@api_bp.delete("/carrinho/itens/<int:photo_id>")
def remover_item(photo_id: int):
    remove_item(photo_id)
    return jsonify(carrinho_para_json())
