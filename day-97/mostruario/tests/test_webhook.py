import time

from sqlalchemy import func, select

from app.extensions import db
from app.models import Order, StripeEvent
from app.simulacao import CENARIOS, assinar, corpo_evento, montar_evento

SEGREDO = "whsec_falso"


def _pedido_pendente(cliente, foto_id):
    cliente.post(f"/carrinho/adicionar/{foto_id}", data={"quantidade": 1, "next": "/carrinho"})
    cliente.post("/finalizar-compra")


def _evento(app, cenario, pedido_id=1):
    with app.app_context():
        pedido = db.session.get(Order, pedido_id)
        return montar_evento(cenario, pedido.id, pedido.stripe_session_id, pedido.total_cents)


def _enviar(cliente, evento=None, segredo=SEGREDO, timestamp=None, corpo=None):
    corpo = corpo if corpo is not None else corpo_evento(evento)
    cabecalho = assinar(corpo, segredo, timestamp)
    return cliente.post(
        "/stripe/webhook",
        data=corpo,
        headers={"Stripe-Signature": cabecalho, "Content-Type": "application/json"},
    )


def _estado(app, pedido_id=1):
    with app.app_context():
        pedido = db.session.get(Order, pedido_id)
        eventos = db.session.scalar(select(func.count(StripeEvent.id)))
        return pedido.status, pedido.review_note, eventos


def test_evento_pago_confirma_o_pedido(app, cliente_logado, foto_id, stripe_falso):
    _pedido_pendente(cliente_logado, foto_id)
    resposta = _enviar(cliente_logado, _evento(app, "pago"))
    assert resposta.status_code == 200
    status, _, eventos = _estado(app)
    assert status == "paid"
    assert eventos == 1


def test_evento_repetido_so_e_processado_uma_vez(app, cliente_logado, foto_id, stripe_falso):
    _pedido_pendente(cliente_logado, foto_id)
    evento = _evento(app, "pago")
    primeira = _enviar(cliente_logado, evento)
    segunda = _enviar(cliente_logado, evento)
    assert primeira.status_code == 200 and segunda.status_code == 200
    assert "duplicado" in segunda.get_data(as_text=True)
    status, _, eventos = _estado(app)
    assert status == "paid"
    assert eventos == 1


def test_valor_adulterado_vai_para_analise(app, cliente_logado, foto_id, stripe_falso):
    _pedido_pendente(cliente_logado, foto_id)
    _enviar(cliente_logado, _evento(app, "valor_adulterado"))
    status, nota, _ = _estado(app)
    assert status == "review"
    assert "valor cobrado" in nota


def test_moeda_errada_vai_para_analise(app, cliente_logado, foto_id, stripe_falso):
    _pedido_pendente(cliente_logado, foto_id)
    _enviar(cliente_logado, _evento(app, "moeda_errada"))
    status, nota, _ = _estado(app)
    assert status == "review"
    assert "moeda" in nota


def test_pagamento_recusado_marca_falha(app, cliente_logado, foto_id, stripe_falso):
    _pedido_pendente(cliente_logado, foto_id)
    _enviar(cliente_logado, _evento(app, "recusado"))
    assert _estado(app)[0] == "failed"


def test_sessao_expirada_marca_expirado(app, cliente_logado, foto_id, stripe_falso):
    _pedido_pendente(cliente_logado, foto_id)
    _enviar(cliente_logado, _evento(app, "expirado"))
    assert _estado(app)[0] == "expired"


def test_expiracao_nao_desfaz_pagamento_confirmado(app, cliente_logado, foto_id, stripe_falso):
    _pedido_pendente(cliente_logado, foto_id)
    _enviar(cliente_logado, _evento(app, "pago"))
    _enviar(cliente_logado, _evento(app, "expirado"))
    assert _estado(app)[0] == "paid"


def test_pagamento_assincrono_pendente_depois_confirmado(app, cliente_logado, foto_id, stripe_falso):
    _pedido_pendente(cliente_logado, foto_id)
    _enviar(cliente_logado, _evento(app, "pendente"))
    assert _estado(app)[0] == "pending"
    _enviar(cliente_logado, _evento(app, "pendente_confirmado"))
    assert _estado(app)[0] == "paid"


def test_assinatura_falsa_e_recusada(app, cliente_logado, foto_id, stripe_falso):
    _pedido_pendente(cliente_logado, foto_id)
    resposta = _enviar(cliente_logado, _evento(app, "pago"), segredo="whsec_errado")
    assert resposta.status_code == 400
    status, _, eventos = _estado(app)
    assert status == "pending"
    assert eventos == 0


def test_evento_antigo_e_recusado(app, cliente_logado, foto_id, stripe_falso):
    _pedido_pendente(cliente_logado, foto_id)
    resposta = _enviar(cliente_logado, _evento(app, "pago"), timestamp=int(time.time()) - 1000)
    assert resposta.status_code == 400
    assert _estado(app)[0] == "pending"


def test_corpo_alterado_depois_de_assinado_e_recusado(app, cliente_logado, foto_id, stripe_falso):
    _pedido_pendente(cliente_logado, foto_id)
    evento = _evento(app, "recusado")
    corpo = corpo_evento(evento)
    cabecalho = assinar(corpo, SEGREDO)
    # Alguém troca o tipo do evento depois de assinado: a assinatura deixa de bater.
    adulterado = corpo.replace(b"async_payment_failed", b"async_payment_succeeded")
    resposta = cliente_logado.post(
        "/stripe/webhook",
        data=adulterado,
        headers={"Stripe-Signature": cabecalho, "Content-Type": "application/json"},
    )
    assert resposta.status_code == 400
    assert _estado(app)[0] == "pending"


def test_evento_de_outro_tipo_e_ignorado(app, cliente_logado, foto_id, stripe_falso):
    _pedido_pendente(cliente_logado, foto_id)
    evento = _evento(app, "pago")
    evento["type"] = "customer.created"
    resposta = _enviar(cliente_logado, evento)
    assert resposta.status_code == 200
    assert "ignorado" in resposta.get_data(as_text=True)
    assert _estado(app)[2] == 0


def test_pedido_inexistente_nao_quebra_o_webhook(app, cliente_logado, foto_id, stripe_falso):
    _pedido_pendente(cliente_logado, foto_id)
    evento = _evento(app, "pago")
    evento["data"]["object"]["id"] = "cs_test_que_nao_existe"
    evento["data"]["object"]["metadata"] = {"order_id": "99999"}
    resposta = _enviar(cliente_logado, evento)
    assert resposta.status_code == 200
    assert "sem_pedido" in resposta.get_data(as_text=True)


def test_falha_interna_desfaz_tudo_e_pede_nova_entrega(app, cliente_logado, foto_id, stripe_falso, monkeypatch):
    _pedido_pendente(cliente_logado, foto_id)

    def quebrar(pedido, sessao):
        raise RuntimeError("falha simulada no banco")

    monkeypatch.setattr("app.payments.aplicar_pagamento", quebrar)
    resposta = _enviar(cliente_logado, _evento(app, "pago"))
    # 500 faz o Stripe tentar de novo. O registro do evento também foi desfeito.
    assert resposta.status_code == 500
    status, _, eventos = _estado(app)
    assert status == "pending"
    assert eventos == 0


def test_webhook_sem_segredo_configurado(app, cliente_logado, foto_id, stripe_falso):
    _pedido_pendente(cliente_logado, foto_id)
    app.config["STRIPE_WEBHOOK_SECRET"] = ""
    resposta = _enviar(cliente_logado, _evento(app, "pago"))
    assert resposta.status_code == 500


def test_todos_os_cenarios_do_simulador_batem_com_o_resultado_esperado(app, cliente_logado, foto_id, stripe_falso):
    """Garante que o simulador (simular_pagamento.py) usa cenários que o site entende."""
    for nome, cfg in CENARIOS.items():
        _pedido_pendente(cliente_logado, foto_id)
        with app.app_context():
            pedido = db.session.scalar(select(Order).order_by(Order.id.desc()))
            pedido_id = pedido.id
        evento = _evento(app, nome, pedido_id)
        segredo = cfg.get("segredo", SEGREDO)
        resposta = None
        for _ in range(cfg.get("envios", 1)):
            resposta = _enviar(cliente_logado, evento, segredo=segredo)
        assert resposta.status_code == cfg["esperado_http"], nome
        with app.app_context():
            assert db.session.get(Order, pedido_id).status == cfg["esperado_status"], nome


def test_segredo_com_formato_de_chave_publicavel_e_recusado(app, cliente_logado, foto_id, stripe_falso):
    """Com pk_ no lugar do whsec_, o site não aceita eventos, mesmo que a assinatura bata."""
    _pedido_pendente(cliente_logado, foto_id)
    segredo_errado = "pk_test_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4"
    app.config["STRIPE_WEBHOOK_SECRET"] = segredo_errado
    resposta = _enviar(cliente_logado, _evento(app, "pago"), segredo=segredo_errado)
    assert resposta.status_code == 500
    assert _estado(app)[0] == "pending"
