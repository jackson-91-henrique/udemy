"""Simulação de eventos do Stripe, sem cartão e sem internet.

Usado pelos testes e pelo script simular_pagamento.py. A assinatura segue o esquema
descrito na documentação do Stripe:

    Stripe-Signature: t=<timestamp>,v1=<HMAC-SHA256 de "<timestamp>.<corpo>" com o segredo>

O site verifica essa assinatura com a biblioteca oficial do Stripe, então o teste
confere de verdade o caminho do webhook.
"""
import hashlib
import hmac
import json
import time
import uuid
from typing import Optional

# Cada cenário descreve o evento que o Stripe enviaria e o resultado esperado no site.
CENARIOS = {
    "pago": {
        "evento": "checkout.session.completed",
        "pagamento": "paid",
        "status_sessao": "complete",
        "esperado_status": "paid",
        "esperado_http": 200,
    },
    "duplicado": {
        "evento": "checkout.session.completed",
        "pagamento": "paid",
        "status_sessao": "complete",
        "envios": 2,
        "esperado_status": "paid",
        "esperado_http": 200,
    },
    "pendente": {
        "evento": "checkout.session.completed",
        "pagamento": "unpaid",
        "status_sessao": "complete",
        "esperado_status": "pending",
        "esperado_http": 200,
    },
    "pendente_confirmado": {
        "evento": "checkout.session.async_payment_succeeded",
        "pagamento": "paid",
        "status_sessao": "complete",
        "esperado_status": "paid",
        "esperado_http": 200,
    },
    "recusado": {
        "evento": "checkout.session.async_payment_failed",
        "pagamento": "unpaid",
        "status_sessao": "complete",
        "esperado_status": "failed",
        "esperado_http": 200,
    },
    "expirado": {
        "evento": "checkout.session.expired",
        "pagamento": "unpaid",
        "status_sessao": "expired",
        "esperado_status": "expired",
        "esperado_http": 200,
    },
    "valor_adulterado": {
        "evento": "checkout.session.completed",
        "pagamento": "paid",
        "status_sessao": "complete",
        "valor_extra": 1,
        "esperado_status": "review",
        "esperado_http": 200,
    },
    "moeda_errada": {
        "evento": "checkout.session.completed",
        "pagamento": "paid",
        "status_sessao": "complete",
        "moeda": "usd",
        "esperado_status": "review",
        "esperado_http": 200,
    },
    "assinatura_falsa": {
        "evento": "checkout.session.completed",
        "pagamento": "paid",
        "status_sessao": "complete",
        "segredo": "whsec_segredo_errado",
        "esperado_status": "pending",
        "esperado_http": 400,
    },
}


def assinar(corpo: bytes, segredo: str, timestamp: Optional[int] = None) -> str:
    """Gera o cabeçalho Stripe-Signature para o corpo informado."""
    instante = int(timestamp if timestamp is not None else time.time())
    assinado = f"{instante}.".encode("utf-8") + corpo
    assinatura = hmac.new(segredo.encode("utf-8"), assinado, hashlib.sha256).hexdigest()
    return f"t={instante},v1={assinatura}"


def corpo_evento(evento: dict) -> bytes:
    return json.dumps(evento, separators=(",", ":")).encode("utf-8")


def montar_evento(cenario: str, pedido_id: int, sessao_id: str, total_cents: int) -> dict:
    cfg = CENARIOS[cenario]
    pago = cfg["pagamento"] == "paid"
    objeto = {
        "id": sessao_id,
        "object": "checkout.session",
        "mode": "payment",
        "status": cfg["status_sessao"],
        "payment_status": cfg["pagamento"],
        "amount_total": total_cents + cfg.get("valor_extra", 0),
        "currency": cfg.get("moeda", "brl"),
        "client_reference_id": str(pedido_id),
        "metadata": {"order_id": str(pedido_id)},
        "payment_intent": f"pi_teste_{uuid.uuid4().hex[:16]}" if pago else None,
    }
    return {
        "id": f"evt_teste_{uuid.uuid4().hex[:24]}",
        "object": "event",
        "type": cfg["evento"],
        "data": {"object": objeto},
    }
