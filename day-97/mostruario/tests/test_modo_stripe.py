"""Regras de modo (teste ou produção) e da URL pública usada pelo Stripe."""
import pytest

from app import create_app
from app.payments import chave_valida, modo_stripe


def test_chave_de_exemplo_do_env_example_nao_e_valida():
    # O texto que vem no .env.example não pode ser tratado como chave real.
    assert not chave_valida("sk_test_cole_sua_chave_aqui")
    assert not chave_valida("sk_test_coloque_sua_chave_aqui")


def test_chave_no_formato_do_stripe_e_valida():
    assert chave_valida("sk_test_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4")
    assert chave_valida("sk_live_" + "Z9y8X7w6V5u4T3s2R1q0P9o8N7m6")


def test_chave_curta_ou_sem_formato_nao_e_valida():
    assert not chave_valida("")
    assert not chave_valida(None)
    assert not chave_valida("sk_test_falsa")
    assert not chave_valida("pk_test_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4")


def test_modo_com_placeholder_e_none(app):
    app.config["STRIPE_SECRET_KEY"] = "sk_test_cole_sua_chave_aqui"
    with app.app_context():
        assert modo_stripe() is None


def test_modo_teste_e_modo_producao(app):
    with app.app_context():
        app.config["STRIPE_SECRET_KEY"] = "sk_test_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4"
        assert modo_stripe() == "teste"
        app.config["STRIPE_SECRET_KEY"] = "sk_live_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4"
        assert modo_stripe() == "producao"


def test_success_url_usa_site_url_publico(app, cliente_logado, foto_id, stripe_falso):
    app.config["SITE_URL"] = "https://loja.exemplo.com"
    cliente_logado.post(f"/carrinho/adicionar/{foto_id}", data={"quantidade": 1, "next": "/carrinho"})
    cliente_logado.post("/finalizar-compra")
    enviado = stripe_falso.criacoes[0]
    assert enviado["success_url"].startswith("https://loja.exemplo.com/checkout/sucesso?session_id=")
    assert enviado["cancel_url"] == "https://loja.exemplo.com/checkout/cancelado"


def test_producao_exige_site_url_https(tmp_path):
    with pytest.raises(RuntimeError):
        create_app(
            {
                "APP_ENV": "producao",
                "SECRET_KEY": "uma-chave-propria-e-longa",
                "SITE_URL": "",
                "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'p.db').as_posix()}",
            }
        )


def test_sessao_nao_envia_chave_de_idempotencia_manual(cliente_logado, foto_id, stripe_falso):
    cliente_logado.post(f"/carrinho/adicionar/{foto_id}", data={"quantidade": 1, "next": "/carrinho"})
    cliente_logado.post("/finalizar-compra")
    assert "idempotency_key" not in stripe_falso.criacoes[0]


def test_painel_de_cartoes_aparece_no_modo_de_teste(app, client, foto_id):
    client.post(f"/carrinho/adicionar/{foto_id}", data={"quantidade": 1, "next": "/carrinho"})
    html = client.get("/carrinho").get_data(as_text=True)
    assert "Cartões de teste" in html
    assert "4242 4242 4242 4242" in html
    assert "4000 0025 0000 3155" in html
    assert "4000 0000 0000 9995" in html
    assert "4000 0007 6000 0002" in html


def test_painel_de_cartoes_some_no_modo_real(app, client, foto_id):
    app.config["STRIPE_SECRET_KEY"] = "sk_live_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4"
    client.post(f"/carrinho/adicionar/{foto_id}", data={"quantidade": 1, "next": "/carrinho"})
    html = client.get("/carrinho").get_data(as_text=True)
    assert "Cartões de teste" not in html
    assert "4242 4242 4242 4242" not in html
