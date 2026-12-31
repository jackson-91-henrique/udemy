# Correções da versão 3

## Por que o erro de SQLAlchemy continuou

O terminal mostrou `Collecting SQLAlchemy==2.0.36` e `stripe<13.0,>=8.0`. Esses são os valores
do `requirements.txt` antigo. A pasta do projeto ainda não tinha o ZIP mais recente.
A correção de SQLAlchemy já estava na versão 2 (`SQLAlchemy==2.0.59`), mas o arquivo não foi
extraído para a pasta. O README e o `docs/SOLUCAO_DE_PROBLEMAS.md` agora incluem um comando para conferir a versão.

## Pagamento: o que estava incompleto e foi corrigido

| Item | Antes | Agora |
|---|---|---|
| Conferência do pagamento | Só `payment_status == paid` | Confere também valor, moeda, sessão e identificador do pedido |
| Divergência | Pedido liberado mesmo com valor diferente | Pedido vai para "Em análise" e nada é liberado |
| Eventos repetidos | Processados de novo a cada entrega | Cada evento é registrado e processado uma única vez |
| Falha interna no webhook | Podia deixar o estado pela metade | Tudo é desfeito e o site responde 500, para o Stripe tentar de novo |
| Pagamento recusado | Sem tratamento | Estado "Pagamento não aprovado" |
| Sessão expirada | Ficava "aguardando" para sempre | Estado "Pagamento expirado", vindo do webhook |
| Pagamento assíncrono (que demora) | Não tratado | Fica "Aguardando" e é liberado quando o Stripe confirmar |
| Validade da página de pagamento | Padrão do Stripe (24 h) | 60 minutos, configurável |
| Clique duplo em "Finalizar compra" | Podia criar dois pedidos | Botão desabilitado após o primeiro envio |
| Modo de teste | Sem aviso | Faixa amarela no topo quando a chave é de teste |
| Chave de exemplo | Era tratada como chave válida | Só é aceita se começar com `sk_` e não for o texto de exemplo |
| Produção | Sem proteções | Exige `SECRET_KEY` própria e cookie somente por HTTPS |
| Retomar pagamento | Impossível | "Continuar pagamento" em pedidos pendentes |
| Testes do webhook | Simulados sem assinatura | Assinatura real HMAC, verificada pela biblioteca oficial |
| Teste de contrato | Não existia | Confere cada parâmetro enviado contra o tipo oficial da biblioteca |
| Teste contra o Stripe | Não existia | `tests/test_stripe_real.py`, ativado com `RUN_STRIPE_TESTS=1` |
| Simulador de pagamento | Não existia | `simular_pagamento.py`, com 9 cenários, pela rede |

## Banco de dados

Novas colunas em `orders` (`stripe_payment_intent`, `checkout_url`, `review_note`) e nova tabela `stripe_events`.
As tabelas são criadas automaticamente. Se você já tinha um banco de testes antigo, apague `instance\mostruario.db`
para recriá-lo com o novo formato.

## Testes

- 70 testes passam e 1 é pulado (o que fala com a API real do Stripe).
- Rodados em Python 3.10, 3.12, 3.13 e 3.14, três vezes em cada versão, com avisos tratados como erro.
- O simulador foi executado pela rede com o servidor real, nos 9 cenários.

## O que não foi possível testar aqui

A API do Stripe não é acessível a partir deste ambiente. Por isso, a criação de sessões e a
confirmação com cartões reais de teste precisam ser feitas na sua máquina, com a sua chave `sk_test_`
(veja `docs/PAGAMENTOS.md`, níveis 3 e 4).
