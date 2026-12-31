"""Teste de integração com a API REAL do Stripe, em modo de teste.

Fica desligado por padrão. Para rodar, use uma chave sk_test_ no .env e:
    RUN_STRIPE_TESTS=1 python -m pytest tests/test_stripe_real.py -v

Cria uma sessão de Checkout de verdade na sua conta de teste. Nenhuma cobrança é feita.
"""
import os

import pytest
from sqlalchemy import select

from app import create_app
from app.extensions import db
from app.models import Order, OrderItem, Photo, User
from app.payments import chave_valida, criar_sessao_checkout, recuperar_sessao

CHAVE = os.environ.get("STRIPE_SECRET_KEY", "")
RODAR = (
    os.environ.get("RUN_STRIPE_TESTS") == "1"
    and chave_valida(CHAVE)
    and CHAVE.startswith("sk_test_")
)

pytestmark = pytest.mark.skipif(
    not RODAR,
    reason="Defina RUN_STRIPE_TESTS=1 e uma chave sk_test_ no .env para testar contra o Stripe.",
)


def test_cria_e_consulta_sessao_na_api_real(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'real.db').as_posix()}",
            "STRIPE_SECRET_KEY": CHAVE,
        }
    )
    try:
        with app.app_context():
            usuario = User(name="Teste API", email="api.real@exemplo.com")
            usuario.set_password("segredo123")
            db.session.add(usuario)
            db.session.flush()
            foto = db.session.scalar(select(Photo).order_by(Photo.id))
            pedido = Order(user_id=usuario.id, total_cents=foto.price_cents, status="pending")
            pedido.items.append(
                OrderItem(photo_id=foto.id, title=foto.title, unit_price_cents=foto.price_cents, quantity=1)
            )
            db.session.add(pedido)
            db.session.commit()

            with app.test_request_context():
                sessao = criar_sessao_checkout(pedido, "api.real@exemplo.com")

            assert sessao["url"].startswith("https://checkout.stripe.com/")
            consultada = recuperar_sessao(sessao["id"])
            assert consultada["id"] == sessao["id"]
            assert consultada["payment_status"] == "unpaid"
            assert consultada["amount_total"] == foto.price_cents
    finally:
        with app.app_context():
            db.session.remove()
            db.engine.dispose()
