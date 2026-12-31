"""Testa o pagamento do site sem cartão e sem internet.

Gera eventos do Stripe assinados com o seu STRIPE_WEBHOOK_SECRET e os envia ao site
rodando. O site confere a assinatura, grava o evento e atualiza o pedido, exatamente
como faria com um pagamento real de teste.

Uso, com o site rodando em outra janela do PowerShell (python run.py):

    python simular_pagamento.py --cenario pago
    python simular_pagamento.py --cenario duplicado
    python simular_pagamento.py --cenario valor_adulterado
    python simular_pagamento.py --cenario assinatura_falsa
    python simular_pagamento.py --todos

Cria pedidos de teste no banco do site. Não funciona com chave de produção (sk_live_).
"""
import argparse
import sys
import urllib.error
import urllib.request
import uuid

from sqlalchemy import select

from app import create_app
from app.extensions import db
from app.models import Order, OrderItem, Photo, User
from app.payments import modo_stripe
from app.simulacao import CENARIOS, assinar, corpo_evento, montar_evento

EMAIL_TESTE = "cliente.teste@exemplo.com"
SENHA_TESTE = "teste123456"
NOMES_STATUS = {
    "paid": "Pago",
    "pending": "Aguardando pagamento",
    "review": "Em análise",
    "failed": "Pagamento não aprovado",
    "expired": "Pagamento expirado",
}


def _usuario_de_teste():
    usuario = db.session.scalar(select(User).where(User.email == EMAIL_TESTE))
    if usuario is None:
        usuario = User(name="Cliente de Teste", email=EMAIL_TESTE)
        usuario.set_password(SENHA_TESTE)
        db.session.add(usuario)
        db.session.flush()
    return usuario


def _criar_pedido_de_teste():
    foto = db.session.scalar(select(Photo).order_by(Photo.id))
    usuario = _usuario_de_teste()
    pedido = Order(
        user_id=usuario.id,
        total_cents=foto.price_cents,
        status="pending",
        stripe_session_id=f"cs_teste_{uuid.uuid4().hex[:20]}",
    )
    pedido.items.append(
        OrderItem(photo_id=foto.id, title=foto.title, unit_price_cents=foto.price_cents, quantity=1)
    )
    db.session.add(pedido)
    db.session.commit()
    return pedido.id, pedido.stripe_session_id, pedido.total_cents


def _enviar(url, corpo, cabecalho):
    requisicao = urllib.request.Request(
        url,
        data=corpo,
        method="POST",
        headers={"Content-Type": "application/json", "Stripe-Signature": cabecalho},
    )
    try:
        with urllib.request.urlopen(requisicao, timeout=15) as resposta:
            return resposta.status, resposta.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as erro:
        return erro.code, erro.read().decode("utf-8", "replace")
    except urllib.error.URLError as erro:
        raise SystemExit(
            f"Não consegui conectar em {url}.\n"
            "O site precisa estar rodando em OUTRA janela (python run.py), e essa janela deve ficar aberta.\n"
            "Depois rode o simulador em uma janela separada."
        ) from erro


def _rodar_cenario(app, url, nome):
    cfg = CENARIOS[nome]
    segredo = app.config["STRIPE_WEBHOOK_SECRET"]
    if nome == "assinatura_falsa":
        segredo = cfg["segredo"]

    with app.app_context():
        pedido_id, sessao_id, total = _criar_pedido_de_teste()
        evento = montar_evento(nome, pedido_id, sessao_id, total)
        corpo = corpo_evento(evento)
        cabecalho = assinar(corpo, segredo)

        respostas = [_enviar(url, corpo, cabecalho) for _ in range(cfg.get("envios", 1))]
        codigo, texto = respostas[-1]

        pedido = db.session.get(Order, pedido_id)
        status_final = pedido.status
        nota = pedido.review_note

    ok_http = codigo == cfg["esperado_http"]
    ok_status = status_final == cfg["esperado_status"]
    resultado = "OK" if ok_http and ok_status else "FALHOU"

    print(f"\nCenário: {nome}")
    print(f"  Resposta do site: {codigo} ({texto.strip()})")
    print(f"  Status do pedido nº {pedido_id}: {NOMES_STATUS.get(status_final, status_final)}"
          f" (esperado: {NOMES_STATUS.get(cfg['esperado_status'], cfg['esperado_status'])})")
    if nota:
        print(f"  Motivo registrado: {nota}")
    print(f"  Resultado: {resultado}")
    if codigo == 500 and "configurado" in texto:
        print("  Dica: o STRIPE_WEBHOOK_SECRET do .env está ausente ou errado. Ele precisa começar com whsec_.")
        print("        Rode python verificar_configuracao.py para ver o problema.")
    if codigo == 400 and cfg["esperado_http"] == 200:
        print("  Dica: o site recusou a assinatura. Se você alterou o .env depois de iniciar o site,")
        print("        pare o site (Ctrl + C) e rode python run.py de novo. O site só lê o .env ao iniciar.")
    return ok_http and ok_status


def main() -> int:
    parser = argparse.ArgumentParser(description="Simula eventos de pagamento do Stripe no site.")
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--cenario", choices=sorted(CENARIOS), help="cenário a simular")
    grupo.add_argument("--todos", action="store_true", help="roda todos os cenários")
    parser.add_argument("--url", default="http://127.0.0.1:5000/stripe/webhook", help="endereço do webhook")
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        modo = modo_stripe()
    if modo == "producao":
        print("Este script não roda com chave de produção (sk_live_). Use a chave de teste no .env.")
        return 1
    if not app.config["STRIPE_WEBHOOK_SECRET"]:
        print("Defina STRIPE_WEBHOOK_SECRET no .env antes de simular.")
        return 1

    print("Nota: o simulador usa o mesmo STRIPE_WEBHOOK_SECRET do .env.")
    print("Ele prova que o site e o simulador concordam, mas NÃO prova que o segredo é o do Stripe.")
    print("Para isso, use o stripe listen (veja docs/STRIPE.md).")

    nomes = sorted(CENARIOS) if args.todos else [args.cenario]
    resultados = [_rodar_cenario(app, args.url, nome) for nome in nomes]

    print(f"\n{sum(resultados)} de {len(resultados)} cenários com o resultado esperado.")
    return 0 if all(resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
