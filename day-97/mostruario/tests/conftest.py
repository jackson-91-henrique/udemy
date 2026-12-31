import pytest
import stripe

from app import create_app
from app.extensions import db


class StripeFalso:
    """Imita a API de Checkout do Stripe, sem acessar a internet.

    Guarda as sessões criadas e permite simular o que o Stripe responderia depois
    do pagamento: pago, pendente, valor diferente, moeda diferente ou erro na criação.
    """

    def __init__(self):
        self.criacoes = []
        self.sessoes = {}
        self.pagamento = "paid"
        self.valor_extra = 0
        self.moeda = "brl"
        self.erro_na_criacao = None

    def criar(self, **kwargs):
        if self.erro_na_criacao is not None:
            raise self.erro_na_criacao
        self.criacoes.append(kwargs)
        sessao_id = f"cs_test_{len(self.criacoes)}"
        total = sum(
            item["price_data"]["unit_amount"] * item["quantity"] for item in kwargs["line_items"]
        )
        sessao = {
            "id": sessao_id,
            "object": "checkout.session",
            "mode": kwargs["mode"],
            "status": "open",
            "payment_status": "unpaid",
            "amount_total": total,
            "currency": kwargs["line_items"][0]["price_data"]["currency"],
            "client_reference_id": kwargs["client_reference_id"],
            "metadata": kwargs["metadata"],
            "url": f"https://checkout.stripe.com/c/pay/{sessao_id}",
            "payment_intent": None,
        }
        self.sessoes[sessao_id] = sessao
        return dict(sessao)

    def recuperar(self, session_id):
        sessao = dict(self.sessoes[session_id])
        sessao["payment_status"] = self.pagamento
        sessao["amount_total"] += self.valor_extra
        sessao["currency"] = self.moeda
        if self.pagamento == "paid":
            sessao["status"] = "complete"
            sessao["payment_intent"] = f"pi_test_{session_id}"
        return sessao


@pytest.fixture()
def app(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "chave-de-teste",
            "WTF_CSRF_ENABLED": False,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'teste.db').as_posix()}",
            "STRIPE_SECRET_KEY": "sk_test_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4",
            "STRIPE_WEBHOOK_SECRET": "whsec_falso",
        }
    )
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def foto_id(client):
    """Id da primeira foto do catálogo de exemplo."""
    return client.get("/api/fotos").get_json()[0]["id"]


@pytest.fixture()
def stripe_falso(monkeypatch):
    """Troca as chamadas à API do Stripe pelo StripeFalso."""
    falso = StripeFalso()
    monkeypatch.setattr(stripe.checkout.Session, "create", lambda **kwargs: falso.criar(**kwargs))
    monkeypatch.setattr(
        stripe.checkout.Session, "retrieve", lambda session_id, **kwargs: falso.recuperar(session_id)
    )
    return falso


@pytest.fixture()
def cliente_logado(client):
    client.post(
        "/cadastro",
        data={
            "name": "Ana Souza",
            "email": "ana@gmail.com",
            "password": "segredo123",
            "confirm_password": "segredo123",
        },
    )
    return client
