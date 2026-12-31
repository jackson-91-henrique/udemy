"""Pagamentos com o Stripe Checkout.

Fluxo completo:
  1. criar_sessao_checkout(): cria a sessão no Stripe com os preços guardados no banco.
  2. O cliente paga na página segura do Stripe (cartão, 3D Secure etc.).
  3. O Stripe avisa o site pelo webhook (/stripe/webhook). Esta é a confirmação definitiva.
  4. Na volta para o site, checkout_success() também consulta o Stripe, por segurança.

Regras da documentação do Stripe ("Fulfill orders") que este módulo cumpre:
  - a liberação só acontece quando payment_status == "paid";
  - a liberação pode ser chamada várias vezes para o mesmo pagamento sem duplicar nada;
  - o webhook é aceito somente com assinatura válida do segredo whsec_.

Além disso, o pedido só vira "pago" se o valor, a moeda e o pedido confirmados pelo
Stripe baterem com os do site. Qualquer divergência manda o pedido para "em análise".
"""
import re
import time
from typing import List, Optional

import stripe
from flask import current_app, url_for
from sqlalchemy import select

from .extensions import db
from .models import Order, StripeEvent, agora_utc

EVENTOS_CONFIRMACAO = frozenset({
    "checkout.session.completed",
    "checkout.session.async_payment_succeeded",
})
EVENTO_FALHA = "checkout.session.async_payment_failed"
EVENTO_EXPIRACAO = "checkout.session.expired"
EVENTOS_TRATADOS = EVENTOS_CONFIRMACAO | {EVENTO_FALHA, EVENTO_EXPIRACAO}

# Cartões de teste oficiais do Stripe (https://docs.stripe.com/testing).
# Só são mostrados no modo de teste. Em modo real, cartão de teste não é aceito.
CARTOES_TESTE = [
    {"numero": "4242424242424242", "descricao": "Pagamento aprovado"},
    {"numero": "4000002500003155", "descricao": "Exige autenticação 3D Secure (confirme na tela de teste)"},
    {"numero": "4000000000009995", "descricao": "Recusado: saldo insuficiente"},
    {"numero": "4000000760000002", "descricao": "Aprovado, cartão Visa emitido no Brasil"},
]

# Limites impostos pelo Stripe para a expiração de sessões de Checkout.
EXPIRACAO_MIN_MINUTOS = 30
EXPIRACAO_MAX_MINUTOS = 24 * 60


# Formato das chaves secretas do Stripe: sk_test_... (teste) e sk_live_... (produção).
_FORMATO_CHAVE = re.compile(r"sk_(?:test|live)_[A-Za-z0-9]{20,}")


def chave_valida(chave: Optional[str]) -> bool:
    """True só para chaves no formato do Stripe.

    Textos de exemplo como 'sk_test_cole_sua_chave_aqui' são recusados, porque contêm
    underline e são curtos demais para uma chave real.
    """
    return bool(chave) and _FORMATO_CHAVE.fullmatch(chave) is not None


def modo_stripe() -> Optional[str]:
    """'teste', 'producao' ou None quando a chave está ausente ou não tem formato válido."""
    chave = current_app.config.get("STRIPE_SECRET_KEY") or ""
    if not chave_valida(chave):
        return None
    return "producao" if chave.startswith("sk_live_") else "teste"


def stripe_configured() -> bool:
    return modo_stripe() is not None


def _autenticar() -> None:
    stripe.api_key = current_app.config["STRIPE_SECRET_KEY"]
    stripe.max_network_retries = 2


def _url_publica(endpoint: str, **valores) -> str:
    """Monta a URL que o Stripe deve chamar de volta.

    Com SITE_URL definido (produção), usa o endereço público do site. Sem ele, usa o
    endereço da requisição, que funciona em desenvolvimento. Atrás de um proxy, o
    endereço da requisição pode ser interno (ex.: http://127.0.0.1:8000), por isso
    SITE_URL é obrigatório em produção.
    """
    base = current_app.config.get("SITE_URL") or ""
    if base:
        return base + url_for(endpoint, **valores)
    return url_for(endpoint, _external=True, **valores)


def criar_sessao_checkout(pedido: Order, email_cliente: str):
    _autenticar()
    minutos = min(
        max(current_app.config["PAYMENT_EXPIRA_MINUTOS"], EXPIRACAO_MIN_MINUTOS),
        EXPIRACAO_MAX_MINUTOS,
    )
    itens = [
        {
            "quantity": item.quantity,
            "price_data": {
                "currency": current_app.config["CURRENCY"],
                "unit_amount": item.unit_price_cents,
                "product_data": {
                    "name": item.title,
                    "description": "Fotografia de natureza com download em alta resolução",
                },
            },
        }
        for item in pedido.items
    ]
    return stripe.checkout.Session.create(
        mode="payment",
        line_items=itens,
        customer_email=email_cliente,
        client_reference_id=str(pedido.id),
        metadata={"order_id": str(pedido.id)},
        success_url=_url_publica("web.checkout_success") + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=_url_publica("web.checkout_cancel"),
        locale="pt-BR",
        expires_at=int(time.time()) + minutos * 60,
    )
    # Sem idempotency_key manual: a biblioteca do Stripe gera uma chave única para cada
    # requisição POST. Uma chave baseada no número do pedido colidia quando o banco era
    # recriado (os números voltam a 1) e a expiração mudava a cada chamada.


def recuperar_sessao(session_id: str):
    _autenticar()
    return stripe.checkout.Session.retrieve(session_id)


def verificar_evento(payload: bytes, assinatura: str):
    """Confere a assinatura do webhook e a validade do horário (tolerância de 5 minutos)."""
    return stripe.Webhook.construct_event(
        payload, assinatura, current_app.config["STRIPE_WEBHOOK_SECRET"]
    )


def conferir_sessao(pedido: Order, sessao) -> List[str]:
    """Compara a sessão do Stripe com o pedido. Lista vazia significa que tudo bate."""
    problemas = []
    if sessao.get("mode") != "payment":
        problemas.append("modo de pagamento diferente")
    if sessao.get("id") != pedido.stripe_session_id:
        problemas.append("sessão diferente da do pedido")
    if sessao.get("amount_total") != pedido.total_cents:
        problemas.append(
            f"valor cobrado ({sessao.get('amount_total')}) diferente do valor do pedido ({pedido.total_cents})"
        )
    if str(sessao.get("currency") or "").lower() != current_app.config["CURRENCY"]:
        problemas.append("moeda diferente da configurada no site")
    metadados = sessao.get("metadata") or {}
    if str(metadados.get("order_id")) != str(pedido.id):
        problemas.append("pedido não corresponde ao identificador enviado ao Stripe")
    return problemas


def _id_do_pagamento(sessao) -> Optional[str]:
    pagamento = sessao.get("payment_intent")
    if isinstance(pagamento, dict):
        return pagamento.get("id")
    return pagamento


def aplicar_pagamento(pedido: Order, sessao) -> str:
    """Atualiza o pedido de acordo com a sessão do Stripe. Não faz commit."""
    if pedido.status == "paid":
        return "ja_pago"
    if sessao.get("payment_status") != "paid":
        return "aguardando"
    problemas = conferir_sessao(pedido, sessao)
    if problemas:
        pedido.status = "review"
        pedido.review_note = "; ".join(problemas)[:255]
        current_app.logger.warning("Pedido %s enviado para análise: %s", pedido.id, pedido.review_note)
        return "em_analise"
    pedido.status = "paid"
    pedido.paid_at = agora_utc()
    pedido.stripe_payment_intent = _id_do_pagamento(sessao)
    pedido.review_note = None
    return "pago"


def pedido_da_sessao(objeto) -> Optional[Order]:
    sessao_id = objeto.get("id")
    pedido = None
    if sessao_id:
        pedido = db.session.scalar(select(Order).where(Order.stripe_session_id == sessao_id))
    if pedido is None:
        metadados = objeto.get("metadata") or {}
        try:
            pedido = db.session.get(Order, int(metadados.get("order_id")))
        except (TypeError, ValueError):
            pedido = None
    return pedido


def registrar_evento(evento_id: str, tipo: str) -> bool:
    """Grava o evento como processado. Retorna False se ele já tiver sido processado antes."""
    ja_existe = db.session.scalar(select(StripeEvent.id).where(StripeEvent.event_id == evento_id))
    if ja_existe is not None:
        return False
    db.session.add(StripeEvent(event_id=evento_id, event_type=tipo))
    db.session.flush()
    return True


def processar_evento(evento) -> str:
    """Aplica um evento já verificado. Não faz commit: quem chama confirma a transação."""
    tipo = evento["type"]
    if tipo not in EVENTOS_TRATADOS:
        return "ignorado"
    if not registrar_evento(evento["id"], tipo):
        return "duplicado"

    objeto = evento["data"]["object"]
    pedido = pedido_da_sessao(objeto)
    if pedido is None:
        current_app.logger.warning(
            "Evento %s sem pedido correspondente (sessão %s).", evento["id"], objeto.get("id")
        )
        return "sem_pedido"

    if tipo in EVENTOS_CONFIRMACAO:
        return aplicar_pagamento(pedido, objeto)
    if pedido.status == "pending":
        pedido.status = "failed" if tipo == EVENTO_FALHA else "expired"
        return "falhou" if tipo == EVENTO_FALHA else "expirou"
    return "sem_mudanca"
