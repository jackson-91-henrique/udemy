# Correções da versão 6

## O que aconteceu nos seus prints

| Caso | Causa | Situação |
|---|---|---|
| `stripe` não reconhecido, mesmo depois do `winget` | O terminal do PyCharm guarda o `Path` de quando foi aberto | Explicado. Feche e abra o PyCharm (G1 e `docs/STRIPE.md`) |
| `STRIPE_WEBHOOK_SECRET=pk_test_...` | Sem o CLI, a chave publicável foi colada no lugar do `whsec_` | Verificador aponta o erro. O site recusa esse valor. Agora a linha pode ficar vazia |
| `--online` com `[ERRO]` na conta de teste | O verificador tratava a conta de teste como se precisasse estar ativada | **Defeito meu, corrigido.** Na conta de teste viram avisos |
| `Não consegui conectar` no simulador | O `python run.py` estava parado ou ocupava a janela | Mensagem mais clara e explicação no `docs/SOLUCAO_DE_PROBLEMAS.md` (G4) |
| Cartão comum, sem painel de testes | O site não mostrava quais cartões usar | Painel **Cartões de teste** no carrinho, só no modo de teste |

## Correções

| Item | Antes | Agora |
|---|---|---|
| Conta de teste no `--online` | Erro para cadastro incompleto e cobranças | Aviso. Os cartões de teste funcionam mesmo assim |
| Conta real no `--online` | Erro | Continua erro |
| Stripe CLI | Não verificado | `verificar_configuracao.py` mostra se o `stripe` está disponível nesta janela |
| Painel de cartões de teste | Não existia | No carrinho, com botão **Copiar**, só no modo de teste |
| Resumo do verificador | Mandava corrigir mesmo sem erro | Diz `Pronto para testar com os cartões de teste` quando a configuração está certa |
| Mensagem do simulador sem o site | Genérica | Diz em qual janela rodar o site e que ela deve ficar aberta |
| Modelo `.env.example` | Webhook parecia obrigatório | Explica que pode ficar vazio para testar cartões |
| Documentação | Começava pelo Stripe CLI | Começa pelo teste com cartões, sem CLI. O webhook é opcional |

## Testes

- 110 testes passam e 1 é pulado, em Python 3.10, 3.12, 3.13 e 3.14 (três rodadas em cada).
- Novos: os casos reais desta rodada (`tests/test_cenario_do_usuario.py`), o diagnóstico da conta de teste e o painel de cartões no modo de teste e no modo real.

## O que não consegui testar aqui

- A compra real com o cartão de teste e a consulta `--online` precisam da sua chave e da internet. Este ambiente não acessa a API do Stripe.
- A aparência do painel de cartões foi conferida pelo HTML gerado. Confirme no navegador.
