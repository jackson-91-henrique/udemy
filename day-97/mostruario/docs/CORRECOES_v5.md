# Correções da versão 5

## O que cada saída do PowerShell mostrou

| Saída | O que significa | Situação |
|---|---|---|
| `pip install` com `SQLAlchemy==2.0.59` e `waitress==3.0.2` | Ambiente novo, com as versões corretas | OK |
| `Select-String` no `.env` mostrou a linha `ocultei a chave...` | O `.env` tinha texto solto, que o site ignora | Defeito de preenchimento. Agora o verificador aponta |
| `winget install` concluído, depois `stripe não é reconhecido` | As janelas antigas não atualizam o `Path` sozinhas | Explicado em `docs/STRIPE.md` e `docs/SOLUCAO_DE_PROBLEMAS.md` (F2) |
| `pytest`: 78 passed, 1 skipped | Testes passaram | OK |
| `RUN_STRIPE_TESTS=1`: 1 passed | A API real do Stripe aceitou a chave e criou a sessão de Checkout | OK. Primeiro teste de integração que passa de verdade |
| `python run.py` com logs de `POST /stripe/webhook` e `POST /entrar 302` | Site no ar, login funcionando | OK |
| `simular_pagamento.py --todos`: 9 de 9 | O site e o simulador concordam entre si | OK, mas não prova que o segredo é o do Stripe (ver abaixo) |
| Tela com a faixa "Modo de teste" | Chave `sk_test_` | Correto. A faixa estreita era defeito visual, corrigido |

## O defeito mais importante

O `STRIPE_WEBHOOK_SECRET` tinha a chave publicável (`pk_`). Antes desta versão, o site aceitava esse valor.
O simulador passou nos 9 cenários porque usava o mesmo valor errado para assinar. Ou seja, o teste prova que
site e simulador concordam, mas não prova que o segredo é o do Stripe. Os pagamentos reais seriam recusados pelo
webhook, mesmo a página mostrando "Pago" pela volta ao site.

Agora o site recusa segredos sem o formato `whsec_` com uma mensagem clara (erro 500, para o Stripe tentar de novo
depois do conserto), e o verificador aponta a linha exata.

## Correções

| Item | Antes | Agora |
|---|---|---|
| Segredo do webhook com `pk_` | Aceito pelo site | Recusado com erro de configuração |
| Linhas de texto solto no `.env` | Ignoradas sem aviso | Listadas pelo verificador, com o número da linha |
| Chave colada sem o nome da variável | Ignorada sem aviso | Listada, com a chave mascarada |
| `SECRET_KEY` de modelo (`troque-...`) | Contava como definida | Conta como não definida |
| Verificação da configuração | Só nos testes | `verificar_configuracao.py` (`--online` consulta a conta no Stripe) |
| Avisos ao iniciar o site | Pouco detalhados | Mesmo diagnóstico do verificador, sem mostrar chaves inteiras |
| Simulador | Não explicava o limite do teste | Avisa que não prova o segredo do Stripe e indica o `stripe listen` |
| Faixa "Modo de teste" | Ocupava só parte da largura (regra global de parágrafo) | Ocupa a largura toda |
| Modelo de `.env` | Continha comentários que podiam virar texto solto | Só `NOME=valor` e comentários com `#` |
| Modelo de produção | Não existia | `.env.producao.example` |

## Testes

- 101 testes passam e 1 é pulado (o que fala com a API real), em Python 3.10, 3.12, 3.13 e 3.14.
- Novos: diagnóstico completo (chaves trocadas, linhas soltas, consulta à conta com mocks) e segredo `pk_` recusado no webhook.

## Passos para o seu computador

1. Extraia o ZIP da versão 5.
2. Recrie o `.env` a partir do modelo, cole de novo a chave secreta e deixe o segredo do webhook vazio por enquanto.
3. Rode `python verificar_configuracao.py`.
4. Rode `stripe login` e `stripe listen`. Copie o `whsec_` para o `.env` e reinicie o site.
5. Rode o verificador de novo, com `--online`.
