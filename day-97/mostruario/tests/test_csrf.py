"""Testes com a proteção CSRF LIGADA.

Os demais testes desligam o CSRF para focar na regra de negócio. Estes garantem que
os formulários e a API realmente enviam o token, e que o webhook do Stripe fica isento.
"""
import pytest

from app import create_app
from app.extensions import db


@pytest.fixture()
def client_csrf(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "chave-csrf",
            "WTF_CSRF_ENABLED": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'csrf.db').as_posix()}",
            "STRIPE_SECRET_KEY": "sk_test_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4",
            "STRIPE_WEBHOOK_SECRET": "whsec_falso",
        }
    )
    client = application.test_client()
    yield client
    with application.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


def _token(client, caminho="/"):
    """Lê o token CSRF da meta tag que todas as páginas trazem."""
    html = client.get(caminho).get_data(as_text=True)
    marcador = 'name="csrf-token" content="'
    inicio = html.index(marcador) + len(marcador)
    return html[inicio : html.index('"', inicio)]


DADOS_CADASTRO = {
    "name": "Ana Souza",
    "email": "ana.csrf@gmail.com",
    "password": "segredo123",
    "confirm_password": "segredo123",
}


def test_cadastro_sem_token_e_rejeitado(client_csrf):
    resposta = client_csrf.post("/cadastro", data=DADOS_CADASTRO)
    assert resposta.status_code == 400
    assert b"CSRF" in resposta.data


def test_cadastro_com_token_funciona(client_csrf):
    token = _token(client_csrf, "/cadastro")
    resposta = client_csrf.post("/cadastro", data=dict(DADOS_CADASTRO, csrf_token=token))
    assert resposta.status_code == 302


def test_sair_sem_token_e_rejeitado(client_csrf):
    token = _token(client_csrf, "/cadastro")
    client_csrf.post("/cadastro", data=dict(DADOS_CADASTRO, csrf_token=token))
    resposta = client_csrf.post("/sair")
    assert resposta.status_code == 400


def test_adicionar_ao_carrinho_pelo_formulario_com_token(client_csrf):
    foto_id = client_csrf.get("/api/fotos").get_json()[0]["id"]
    token = _token(client_csrf)
    resposta = client_csrf.post(
        f"/carrinho/adicionar/{foto_id}",
        data={"quantidade": 1, "next": "/carrinho", "csrf_token": token},
    )
    assert resposta.status_code == 302


def test_adicionar_ao_carrinho_sem_token_e_rejeitado(client_csrf):
    foto_id = client_csrf.get("/api/fotos").get_json()[0]["id"]
    resposta = client_csrf.post(f"/carrinho/adicionar/{foto_id}", data={"quantidade": 1})
    assert resposta.status_code == 400


def test_api_exige_cabecalho_csrf(client_csrf):
    foto_id = client_csrf.get("/api/fotos").get_json()[0]["id"]
    sem_token = client_csrf.post("/api/carrinho/itens", json={"foto_id": foto_id, "quantidade": 1})
    assert sem_token.status_code == 400

    token = _token(client_csrf)
    com_token = client_csrf.post(
        "/api/carrinho/itens",
        json={"foto_id": foto_id, "quantidade": 1},
        headers={"X-CSRFToken": token},
    )
    assert com_token.status_code == 201


def test_webhook_do_stripe_fica_isento_de_csrf(client_csrf):
    resposta = client_csrf.post(
        "/stripe/webhook",
        data=b"{}",
        headers={"Stripe-Signature": "t=1,v1=invalida"},
    )
    # Sem isenção, o resultado seria 400 por CSRF. Com a isenção, a verificação do
    # Stripe é que recusa a requisição, e a mensagem mostra isso.
    assert resposta.status_code == 400
    assert b"Assinatura" in resposta.data
