"""Carrinho guardado na sessão do navegador.

A sessão guarda apenas {"id_da_foto": quantidade}. Os preços são sempre
lidos do banco na hora de calcular o total, para não confiar no cliente.
"""
from flask import current_app, session

from .extensions import db
from .models import Photo

CART_KEY = "carrinho"


def _load() -> dict:
    return {str(k): int(v) for k, v in session.get(CART_KEY, {}).items()}


def _store(cart: dict) -> None:
    session[CART_KEY] = {k: v for k, v in cart.items() if v > 0}
    session.modified = True


def _limit(quantity: int) -> int:
    return max(0, min(int(quantity), current_app.config["MAX_QUANTITY"]))


def add_item(photo_id: int, quantity: int = 1) -> None:
    cart = _load()
    key = str(photo_id)
    cart[key] = _limit(cart.get(key, 0) + quantity)
    _store(cart)


def set_quantity(photo_id: int, quantity: int) -> None:
    """Define a quantidade exata. Zero remove o item."""
    cart = _load()
    cart[str(photo_id)] = _limit(quantity)
    _store(cart)


def remove_item(photo_id: int) -> None:
    cart = _load()
    cart.pop(str(photo_id), None)
    _store(cart)


def clear_cart() -> None:
    session.pop(CART_KEY, None)


def cart_lines():
    """Retorna (linhas, total_em_centavos). Cada linha é um dicionário."""
    lines = []
    total = 0
    for key, quantity in _load().items():
        photo = db.session.get(Photo, int(key))
        if photo is None or quantity <= 0:
            continue
        subtotal = photo.price_cents * quantity
        total += subtotal
        lines.append({"photo": photo, "quantity": quantity, "subtotal_cents": subtotal})
    return lines, total


def cart_count() -> int:
    return sum(_load().values())
