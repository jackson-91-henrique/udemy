"""Confere se o que o site envia ao Stripe existe no tipo oficial da biblioteca instalada.

Erros de nome de parâmetro só aparecem em produção. Este teste pega o problema antes.
"""
import stripe
from stripe._request_options import extract_options_from_dict


def test_parametros_da_sessao_existem_na_biblioteca(cliente_logado, foto_id, stripe_falso):
    cliente_logado.post(f"/carrinho/adicionar/{foto_id}", data={"quantidade": 2, "next": "/carrinho"})
    cliente_logado.post("/finalizar-compra")

    enviado = stripe_falso.criacoes[0]
    _opcoes, parametros = extract_options_from_dict(enviado)

    tipo = stripe.checkout.Session.CreateParams.__annotations__
    for nome in parametros:
        assert nome in tipo, f"parâmetro '{nome}' não existe em Session.CreateParams"

    assert "idempotency_key" not in parametros  # a biblioteca gera a chave sozinha

    tipo_item = stripe.checkout.Session.CreateParamsLineItem.__annotations__
    tipo_preco = stripe.checkout.Session.CreateParamsLineItemPriceData.__annotations__
    tipo_produto = stripe.checkout.Session.CreateParamsLineItemPriceDataProductData.__annotations__
    for item in parametros["line_items"]:
        for nome in item:
            assert nome in tipo_item, f"'{nome}' não existe em CreateParamsLineItem"
        for nome in item["price_data"]:
            assert nome in tipo_preco, f"'{nome}' não existe em CreateParamsLineItemPriceData"
        for nome in item["price_data"]["product_data"]:
            assert nome in tipo_produto, f"'{nome}' não existe em CreateParamsLineItemPriceDataProductData"


def test_biblioteca_expoe_as_funcoes_usadas(cliente_logado):
    assert callable(stripe.checkout.Session.create)
    assert callable(stripe.checkout.Session.retrieve)
    assert callable(stripe.Webhook.construct_event)
    assert hasattr(stripe, "SignatureVerificationError")
