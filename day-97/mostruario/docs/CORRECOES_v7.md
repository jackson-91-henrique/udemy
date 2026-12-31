# Correções da versão 7

## O que causou os erros do `stripe`

- O `winget` instalou o Stripe CLI e avisou que era preciso reiniciar o terminal.
- O PyCharm e as duas abas do PowerShell foram abertos antes da instalação, então guardam a lista de programas antiga.
- Repetir o comando não resolve, porque a janela continua com a mesma lista.
- O verificador também não enxergava o programa, pelo mesmo motivo.
- A outra aba rodando o site não ajuda: o comando `stripe` precisa rodar em uma janela que conheça o programa.

## O que foi corrigido

| Item | Antes | Agora |
|---|---|---|
| Descobrir o Stripe CLI | Só pelo PATH da janela | Também procura o `stripe.exe` nas pastas do winget |
| Gravar o segredo do webhook | Copiar e colar à mão | `python configurar_webhook.py` grava o `whsec_` no `.env` |
| Diagnóstico do CLI | "não encontrado, feche o PyCharm" | Diz se está instalado e indica o caminho que funciona |
| Chave publicável comentada no `.env` | Não detectada | Verificador aponta a linha |
| Gerar o `SECRET_KEY` | Sem instrução no arquivo | Comando no `.env.example` e na mensagem do verificador |
| Catálogo em produção | Criava as ilustrações de exemplo | `CARREGAR_CATALOGO_DEMO=0` no modelo de produção |
| Cadastro de fotos reais | Não existia | `python gerenciar_catalogo.py adicionar ...` |
| Fechamento do processo do Stripe | Canal de saída ficava aberto | Fechado no `finally` (um teste pegou o defeito) |
| README | Tinha referência ao chat e uma tabela colada sem formatação | Reescrito, com comandos e tabela corretos |

## Respostas às perguntas do `_env` e do README

- Como gerar o `SECRET_KEY`: `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
- O README tinha uma tabela colada sem formatação e uma referência ao chat. Ambos foram corrigidos.
- A linha `#STRIPE_WEBHOOK_SECRET=pk_...` no `.env` deve ser apagada.

## Testes

- 142 passam e 1 é pulado, em Python 3.14, com avisos tratados como erro.
- Novos: localização do Stripe CLI fora do PATH, gravação do segredo sem apagar comentários, simulação do `stripe listen`,
  cadastro de fotos (preço, slug, formato, sufixo de repetido), catálogo de demonstração desligado em produção.

## O que não consegui testar aqui

- O `stripe.exe` real no Windows. Testei com um programa falso que imprime a mesma linha do Stripe CLI.
- A compra real com cartão de teste e a consulta `--online`. Precisam da sua chave e da internet.
