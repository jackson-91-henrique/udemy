# Correções da versão 4

## O que os dois resultados mostraram

1. **Testes e simulador**: a primeira execução passou (70 testes e 9 cenários). Isso confirma que o caminho do webhook funciona.
2. **Teste contra a API real, primeira tentativa**: `Invalid API Key provided: sk_test_...aqui`. A chave lida do `.env` era o texto de exemplo.
   O site também reconhecia esse texto como chave válida (`sk_test_cole_sua_chave_aqui` virava modo de teste).
3. **Teste contra a API real, segunda tentativa**: `Keys for idempotent requests can only be used with the same parameters`.
   O projeto mandava uma chave manual `checkout-pedido-<número>`. Com o banco recriado, o pedido 1 reaparecia com outra expiração,
   e o Stripe recusava a chave repetida. A biblioteca já gera uma chave única por requisição.
4. **Simulador que falha depois de funcionar**: `Assinatura inválida` em todos os cenários. O `.env` mudou e o site não foi reiniciado.
   O site guarda o segredo na inicialização. O simulador lê o `.env` a cada execução, então os dois ficaram diferentes.

## Correções

| Item | Antes | Agora |
|---|---|---|
| Chave de exemplo | `sk_test_cole_sua_chave_aqui` era aceita como chave de teste | Só chaves no formato do Stripe são aceitas (`chave_valida`) |
| Chave de idempotência | Manual, por número do pedido | Removida. A biblioteca do Stripe gera a chave |
| URLs de retorno (sucesso e cancelamento) | Montadas com o endereço da requisição | Usam `SITE_URL` quando definido. Obrigatório em produção |
| Produção sem HTTPS | Aceitava | Recusa iniciar sem `SITE_URL` em `https://` |
| Servidor de produção | `python run.py` (servidor de desenvolvimento) | Waitress, com `waitress-serve --call app:create_app` |
| Modo de depuração | Ligado sempre | Ligado só em desenvolvimento |
| Chave x ambiente | Sem aviso | Log de erro quando a chave de produção está em desenvolvimento, ou a de teste em produção |
| Simulador com assinatura recusada | Mostrava só "Assinatura inválida" | Explica que o site precisa ser reiniciado depois de editar o `.env` |
| Teste contra a API real | Falhava com chave de exemplo | Só roda com chave de formato válido e `RUN_STRIPE_TESTS=1` |

## Testes

- 78 testes passam e 1 é pulado (o que fala com a API real), em Python 3.10, 3.12, 3.13 e 3.14, três rodadas em cada.
- Oito testes novos cobrem: chave de exemplo, formato de chave, `SITE_URL`, guarda de produção e ausência de chave manual.

## O que mudou no requisito

- `waitress==3.0.2` entrou no `requirements.txt`. Recrie o `venv` para instalá-lo.
- O banco não mudou de formato nesta versão.

## O que não consegui testar aqui

A API do Stripe não é acessível deste ambiente. O teste contra a API real (`tests/test_stripe_real.py`) precisa ser rodado na sua máquina,
com a sua chave `sk_test_`. Ele deve passar agora que a chave manual foi removida.
