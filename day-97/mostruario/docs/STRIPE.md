# Chaves do Stripe e Stripe CLI

## 1. Qual chave vai em cada lugar

No painel do Stripe, em **Chaves de API**, aparecem duas chaves. Só uma delas é usada aqui.

| Nome no `.env` | Qual chave é | Começa com | Onde está |
|---|---|---|---|
| `STRIPE_SECRET_KEY` | **Chave secreta** | `sk_test_` (teste) ou `sk_live_` (real) | linha **Chave secreta** |
| `STRIPE_WEBHOOK_SECRET` | **Segredo do webhook** | `whsec_` | não aparece na tela de chaves. Vem do `configurar_webhook.py` (teste) ou do endpoint em **Webhooks** (real) |
| — | **Chave publicável** | `pk_` | linha **Chave publicável**. **Não é usada** neste projeto |

Erro comum: colar a chave `pk_` no `STRIPE_WEBHOOK_SECRET`, ou deixar a linha `#STRIPE_WEBHOOK_SECRET=pk_...` no `.env`.
O verificador aponta as duas situações. Apague essas linhas e use o `configurar_webhook.py`.

Dica: a chave secreta aparece mascarada no painel. Use o ícone de copiar ao lado dela para pegar o valor inteiro.
Não crie chaves novas à toa.

## 2. Caminho recomendado: configurar_webhook.py

Esse programa não depende do `PATH` do Windows. Ele procura o `stripe.exe` nas pastas onde o winget instala programas.

Com o site rodando em outra aba:

```powershell
python configurar_webhook.py --login
python configurar_webhook.py
```

- `--login` entra na sua conta do Stripe. Quando aparecer `Press enter to open the browser (^C to quit)`, pressione **Enter nessa mesma janela**. O navegador abre. Confirme que o código mostrado no terminal é o mesmo da página e volte ao terminal. Faça isso uma vez.
- O segundo comando pede ao Stripe CLI só o segredo (`stripe listen --print-secret`), grava o `whsec_` no `.env` e depois continua ouvindo os eventos. O segredo não muda entre as reinicializações.
- Depois de gravado, reinicie o site: na aba do site, `Ctrl + C`, e `python run.py` de novo.

Se o segundo comando responder que é preciso fazer login, rode o `--login` antes.

Deixe a aba do `configurar_webhook.py` aberta enquanto testa. Para parar, use `Ctrl + C`.

## 3. Por que `stripe` "não é reconhecido" depois da instalação

O `winget install Stripe.StripeCLI` atualiza a lista de programas do Windows (o `PATH`). Mas cada janela do PowerShell,
e cada terminal do PyCharm, guarda a lista que tinha quando foi aberta. Por isso:

- `python` funciona, porque o `venv` é ativado pelo caminho completo dentro da pasta do projeto;
- `stripe` não funciona nas janelas que já estavam abertas antes da instalação, mesmo que a outra aba esteja rodando o site.
  A outra aba não ajuda: o comando `stripe` precisa ser executado em uma janela que enxergue o programa.

Três caminhos, do mais simples ao mais trabalhoso:

1. Use o `python configurar_webhook.py` (seção 2). Ele funciona sem mexer no `PATH`.
2. Feche o **PyCharm inteiro** e abra de novo. Fechar só a aba do terminal não basta.
3. Atualize o `PATH` só da janela atual:
   ```powershell
   $env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
   stripe --version
   ```

Para verificar onde o programa está instalado:

```powershell
Get-ChildItem -Path "$env:LOCALAPPDATA\Microsoft\WinGet" -Recurse -Filter stripe.exe -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
```

Se a busca não achar nada, a instalação não aconteceu. Rode `winget install Stripe.StripeCLI` em uma janela nova e leia a mensagem final.

## 4. Stripe CLI direto (opcional)

Se preferir os comandos originais, com o programa reconhecido pela janela:

```powershell
stripe login
stripe listen --forward-to localhost:5000/stripe/webhook
```

A linha `Ready! Your webhook signing secret is 'whsec_...'` traz o segredo. Copie para `STRIPE_WEBHOOK_SECRET` no `.env`,
reinicie o site, e pronto.

Para confirmar que a ligação funciona, sem cartão:

```powershell
stripe trigger checkout.session.completed
```

O site responde `ok: sem_pedido`, porque o evento de exemplo não tem um pedido seu. Isso prova que a ligação está certa.

## 5. Webhook no painel (só para o modo real)

No painel do Stripe, em **Desenvolvedores > Webhooks**, crie um endpoint apontando para `https://SEU-DOMINIO/stripe/webhook`
e copie o **Segredo de assinatura** (`whsec_...`) desse endpoint. Ele só funciona com o site publicado em HTTPS.
Veja `docs/PRODUCAO.md`.
