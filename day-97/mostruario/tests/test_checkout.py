from sqlalchemy import select

from app.extensions import db
from app.models import Order


def _adicionar(client, foto_id, quantidade=1):
    client.post(f"/carrinho/adicionar/{foto_id}", data={"quantidade": quantidade, "next": "/carrinho"})


def _pedido(app):
    """Lê o pedido mais recente diretamente do banco."""
    with app.app_context():
        pedido = db.session.scalar(select(Order).order_by(Order.id.desc()))
        return {
            "id": pedido.id,
            "status": pedido.status,
            "total": pedido.total_cents,
            "sessao": pedido.stripe_session_id,
            "url": pedido.checkout_url,
            "pagamento": pedido.stripe_payment_intent,
            "nota": pedido.review_note,
        }


def test_finalizar_compra_exige_login(client, foto_id):
    _adicionar(client, foto_id)
    resposta = client.post("/finalizar-compra")
    assert resposta.status_code == 302
    assert "/entrar" in resposta.headers["Location"]


def test_carrinho_vazio_nao_cria_pedido(cliente_logado, stripe_falso):
    resposta = cliente_logado.post("/finalizar-compra")
    assert resposta.status_code == 302
    assert stripe_falso.criacoes == []


def test_sem_chave_configurada_mostra_aviso(app, cliente_logado, foto_id):
    app.config["STRIPE_SECRET_KEY"] = ""
    _adicionar(cliente_logado, foto_id)
    resposta = cliente_logado.post("/finalizar-compra", follow_redirects=True)
    assert "Os pagamentos ainda não estão configurados" in resposta.get_data(as_text=True)


def test_chave_de_exemplo_nao_e_considerada_valida(app, cliente_logado, foto_id):
    app.config["STRIPE_SECRET_KEY"] = "sk_test_coloque_sua_chave_aqui"
    _adicionar(cliente_logado, foto_id)
    resposta = cliente_logado.post("/finalizar-compra", follow_redirects=True)
    assert "Os pagamentos ainda não estão configurados" in resposta.get_data(as_text=True)


def test_cria_sessao_com_os_dados_corretos(app, cliente_logado, foto_id, stripe_falso):
    _adicionar(cliente_logado, foto_id, quantidade=2)
    resposta = cliente_logado.post("/finalizar-compra")

    assert resposta.status_code == 303
    assert resposta.headers["Location"] == "https://checkout.stripe.com/c/pay/cs_test_1"

    enviado = stripe_falso.criacoes[0]
    assert enviado["mode"] == "payment"
    assert enviado["line_items"][0]["quantity"] == 2
    assert enviado["line_items"][0]["price_data"]["unit_amount"] == 8990
    assert enviado["line_items"][0]["price_data"]["currency"] == "brl"
    assert enviado["locale"] == "pt-BR"
    assert "{CHECKOUT_SESSION_ID}" in enviado["success_url"]
    assert enviado["cancel_url"].endswith("/checkout/cancelado")
    assert enviado["metadata"]["order_id"] == enviado["client_reference_id"]

    pedido = _pedido(app)
    assert pedido["status"] == "pending"
    assert pedido["total"] == 2 * 8990
    assert pedido["sessao"] == "cs_test_1"
    assert pedido["url"] == "https://checkout.stripe.com/c/pay/cs_test_1"


def test_falha_do_stripe_marca_pedido_cancelado(app, cliente_logado, foto_id, stripe_falso):
    stripe_falso.erro_na_criacao = RuntimeError("Stripe indisponível")
    _adicionar(cliente_logado, foto_id)
    resposta = cliente_logado.post("/finalizar-compra", follow_redirects=True)
    assert "Não foi possível iniciar o pagamento" in resposta.get_data(as_text=True)
    assert _pedido(app)["status"] == "cancelled"


def test_pagamento_confirmado_libera_o_pedido(app, cliente_logado, foto_id, stripe_falso):
    _adicionar(cliente_logado, foto_id)
    cliente_logado.post("/finalizar-compra")

    resposta = cliente_logado.get("/checkout/sucesso?session_id=cs_test_1")
    assert "Pagamento confirmado" in resposta.get_data(as_text=True)

    pedido = _pedido(app)
    assert pedido["status"] == "paid"
    assert pedido["pagamento"] == "pi_test_cs_test_1"
    assert cliente_logado.get("/api/carrinho").get_json()["itens"] == []

    assert "Baixar arquivo" in cliente_logado.get("/minha-conta/pedidos").get_data(as_text=True)
    download = cliente_logado.get(f"/minha-conta/baixar/{foto_id}")
    assert download.status_code == 200
    assert "attachment" in download.headers["Content-Disposition"]
    download.close()


def test_valor_diferente_do_pedido_vai_para_analise(app, cliente_logado, foto_id, stripe_falso):
    _adicionar(cliente_logado, foto_id)
    cliente_logado.post("/finalizar-compra")
    stripe_falso.valor_extra = 1

    resposta = cliente_logado.get("/checkout/sucesso?session_id=cs_test_1")
    assert "em análise" in resposta.get_data(as_text=True)

    pedido = _pedido(app)
    assert pedido["status"] == "review"
    assert "valor cobrado" in pedido["nota"]
    assert cliente_logado.get(f"/minha-conta/baixar/{foto_id}").status_code == 403


def test_moeda_diferente_vai_para_analise(app, cliente_logado, foto_id, stripe_falso):
    _adicionar(cliente_logado, foto_id)
    cliente_logado.post("/finalizar-compra")
    stripe_falso.moeda = "usd"

    cliente_logado.get("/checkout/sucesso?session_id=cs_test_1")
    pedido = _pedido(app)
    assert pedido["status"] == "review"
    assert "moeda" in pedido["nota"]


def test_pagamento_ainda_nao_confirmado_fica_pendente(app, cliente_logado, foto_id, stripe_falso):
    _adicionar(cliente_logado, foto_id)
    cliente_logado.post("/finalizar-compra")
    stripe_falso.pagamento = "unpaid"

    resposta = cliente_logado.get("/checkout/sucesso?session_id=cs_test_1")
    assert "Pedido recebido" in resposta.get_data(as_text=True)
    assert _pedido(app)["status"] == "pending"


def test_sessao_de_outro_cliente_nao_e_aceita(app, cliente_logado, foto_id, stripe_falso):
    _adicionar(cliente_logado, foto_id)
    cliente_logado.post("/finalizar-compra")
    cliente_logado.post("/sair")

    cliente_logado.post(
        "/cadastro",
        data={
            "name": "Bia Lima",
            "email": "bia@gmail.com",
            "password": "segredo123",
            "confirm_password": "segredo123",
        },
    )
    resposta = cliente_logado.get("/checkout/sucesso?session_id=cs_test_1")
    assert resposta.status_code == 302
    assert "/minha-conta/pedidos" in resposta.headers["Location"]
    assert _pedido(app)["status"] == "pending"


def test_pedidos_mostram_continuar_pagamento(cliente_logado, foto_id, stripe_falso):
    _adicionar(cliente_logado, foto_id)
    cliente_logado.post("/finalizar-compra")
    html = cliente_logado.get("/minha-conta/pedidos").get_data(as_text=True)
    assert "Continuar pagamento" in html
    assert "https://checkout.stripe.com/c/pay/cs_test_1" in html


def test_download_sem_compra_e_bloqueado(cliente_logado, foto_id):
    assert cliente_logado.get(f"/minha-conta/baixar/{foto_id}").status_code == 403
