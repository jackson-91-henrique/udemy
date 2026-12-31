# Correções da versão 9

## O que as suas saídas mostraram

- **O site não iniciava por causa do fuso.** Apareceu `No module named 'tzdata'` seguido de
  `FUSO_HORARIO inválido: America/Sao_Paulo`. O nome do fuso está certo. O venv foi criado antes de o `tzdata`
  entrar no `requirements.txt`, e o Windows não traz a base de fusos. Reproduzi a mesma falha em Linux, simulando a base ausente.
- **Extrair o ZIP por cima não troca o venv.** O ZIP não traz venv, então o venv antigo continuou na pasta.
  Por isso a janela seguiu com `tzdata` ausente, mesmo com os arquivos novos.
- **O horário dos pedidos está correto.** O banco guarda em UTC, e a página converte para `FUSO_HORARIO`.
  A falha era a base de fusos ausente, não a conversão.
- **O `.env` tinha uma linha com `pk_` (chave publicável)** comentada, no lugar onde deveria estar o webhook. Removida.
- **A `SECRET_KEY` estava com o valor de exemplo.** Foi gerada uma chave nova.
- **O README tinha uma tabela solta no final** e citava a versão 7.

## O que foi corrigido

| Item | Antes | Agora |
|---|---|---|
| Fuso sem `tzdata` | O verificador não checava o fuso; o `run.py` dizia "inválido" | O verificador tem a linha `FUSO_HORARIO` com o comando de correção, e sai com erro |
| Instalação | Venv antigo, sem `tzdata` | `instalar.bat` apaga o venv, cria outro, instala o `requirements.txt`, testa o fuso, prepara o banco e verifica o `.env` |
| Banco de dados | Não estava claro quem criava o `mostruario.db` | O `instalar.bat` cria (só se faltar), e o `run.py` também cria na primeira execução. Bancos existentes não mudam |
| Ano do rodapé | Usava o relógio do computador | Usa o `FUSO_HORARIO` do site |
| Webhook | README mandava rodar `stripe login` e `stripe listen` à parte | `configurar_webhook.py --login` e `configurar_webhook.py` fazem tudo. Não precisa dos outros dois |
| `.env` | Linha `pk_` comentada, comentário quebrado e `SECRET_KEY` de exemplo | Só as linhas necessárias, `SECRET_KEY` gerada e `sk_test_` mantida |
| Código | `datetime` sem uso em `app/utils.py` | Removido |
| README | Tabela solta, "versão 7", instalação incompleta | Passo a passo em janelas, banco, webhook, Waitress e contagem de testes |
| Documentação | `ESTRUTURA.md` sem `instalar.bat` nem `stripe_events` | Atualizada, com os itens I4 e I5 em `SOLUCAO_DE_PROBLEMAS.md` |

## Testes

- **153 passam e 1 é pulado**, em Python 3.13 e em Python 3.14.6, com venv novo instalado a partir do `requirements.txt`.
- Novos testes: o fuso aparece no diagnóstico (3 testes) e a mensagem de fuso orienta a instalar o `tzdata` (1 teste).
- **Fluxo do instalador, em Linux, sobre a cópia com o banco do ZIP:** o fuso passou, o banco existente não mudou
  (mesmo hash antes e depois) e o verificador saiu com código 0.
- **Sem a base de fusos do sistema:** o verificador mostra `[ERRO] FUSO_HORARIO` e sai com código 1.
- **Simulador de pagamento (`simular_pagamento.py --todos`) contra o site rodando:** 9 de 9 cenários com o resultado esperado,
  incluindo assinatura falsa, evento duplicado, valor adulterado e moeda errada.
- **Desempenho, em Linux (não é o seu Windows):** cerca de 3 ms por página com o `run.py` e com o Waitress.
  Com pouco tráfego, a diferença é pequena. O Waitress importa mais para várias pessoas ao mesmo tempo.

## O que não consegui testar aqui

- O `instalar.bat` e o PowerShell no Windows. Os comandos foram conferidos em Linux, mas o script não foi executado no Windows.
- A consulta `verificar_configuracao.py --online`, a compra com cartão de teste e o `stripe listen` / `configurar_webhook.py`
  de verdade. Precisam de internet com acesso ao Stripe, que está bloqueado neste ambiente.
- Carga real: o desempenho foi medido com poucas requisições, não com muitos usuários ao mesmo tempo.
