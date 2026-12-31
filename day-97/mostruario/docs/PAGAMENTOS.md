# Pagamentos: testar com os cartões de teste do Stripe

## Comece por aqui (não precisa do Stripe CLI)

Neste modo, a compra é confirmada quando você volta do Stripe para o site. Por isso o webhook pode ficar vazio.

1. Abra o `.env` e confira:
   - `SECRET_KEY` com um texto longo (o verificador mostra como gerar);
   - `STRIPE_SECRET_KEY` com a **chave secreta** `sk_test_...` do painel do Stripe;
   - `STRIPE_WEBHOOK_SECRET` **vazio**.
2. No terminal, dentro da pasta do projeto:
   ```powershell
   python verificar_configuracao.py
   ```
   Não deve aparecer nenhum `[ERRO]`.
3. Deixe o site rodando em uma janela ou aba que não será usada para outros comandos:
   ```powershell
   python run.py
   ```
4. No navegador, abra http://127.0.0.1:5000:
   - escolha uma foto e clique em **Adicionar ao carrinho**;
   - no carrinho, use **Copiar** no cartão que quer testar, no painel **Cartões de teste**;
   - faça login ou crie uma conta e clique em **Finalizar compra**;
   - na página do Stripe, cole o número, digite uma validade futura, CVC `123`, e qualquer nome e CEP;
   - ao concluir, você volta ao site: deve aparecer **Pagamento confirmado**;
   - em **Meus pedidos**, o botão **Baixar arquivo** baixa a foto.

## Cartões de teste

Números oficiais do Stripe (https://docs.stripe.com/testing). Validade: qualquer data futura. CVC: `123`.

| Número | O que acontece |
|---|---|
| `4242 4242 4242 4242` | Aprovado. O pedido vira "Pago" |
| `4000 0025 0000 3155` | Pede autenticação 3D Secure. Confirme na tela de teste do Stripe e o pedido vira "Pago" |
| `4000 0000 0000 9995` | Recusado por saldo insuficiente. A própria página do Stripe mostra a recusa. Nada é cobrado. Você pode tentar outro cartão |
| `4000 0007 6000 0002` | Aprovado. Cartão Visa emitido no Brasil |

**Cartão comum não funciona no modo de teste.** O Stripe recusa, porque no modo de teste nenhuma cobrança real é feita.
Cartão real só funciona no modo real, que é explicado em `docs/PRODUCAO.md`.

## Webhook (opcional, para testar a confirmação automática)

Sem webhook, a compra funciona, mas a confirmação depende de você voltar ao site.
Com webhook, o Stripe avisa o site mesmo que você feche a página.

Com o site rodando em outra aba:

```powershell
python configurar_webhook.py --login
python configurar_webhook.py
```

O segundo comando grava o `whsec_` no `.env`. Reinicie o site e faça uma compra com cartão de teste.
Para detalhes, veja `docs/STRIPE.md`.

Para conferir sem cartão, com o site rodando em outra aba:

```powershell
python simular_pagamento.py --todos
```

Esperado: `9 de 9 cenários com o resultado esperado`. O simulador prova que o site processa os avisos corretamente.
Ele não prova que o segredo é o do Stripe. Para isso, faça uma compra com cartão de teste enquanto o `configurar_webhook.py` está aberto.

## Testes automáticos

```powershell
python -m pytest
```

Resultado esperado: `149 passed, 1 skipped` (o pulado é o teste que fala com a API real, que precisa de `RUN_STRIPE_TESTS=1`).

## Como ir para o modo real

Veja `docs/PRODUCAO.md`. Resumo: a cobrança real depende da chave `sk_live_`, de um domínio com HTTPS e de um endpoint de webhook de produção.
Rodar no seu computador não recebe pagamentos reais, porque o cliente e o Stripe precisam alcançar o site pela internet.

## O que o projeto ainda não faz automaticamente

- Estornos, nota fiscal e e-mail de confirmação são feitos pelo painel do Stripe.
- Pedidos "Em análise" são conferidos pelo painel do Stripe e pelo log do servidor. Não há tela administrativa.

## Horários

Os pedidos são gravados em UTC, que é o padrão do banco. O site mostra os horários no fuso de Brasília
(`FUSO_HORARIO`, padrão `America/Sao_Paulo`). Assim, um pedido feito às 18:33 no relógio do computador aparece como 18:33 em "Meus pedidos".
