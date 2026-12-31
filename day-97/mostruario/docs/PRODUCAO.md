# Como pôr o site em produção (pagamentos reais)

## 0. Antes de tudo: verifique a configuração

Rode no PowerShell, dentro da pasta do projeto:

```powershell
python verificar_configuracao.py
python verificar_configuracao.py --online
```

A primeira versão confere o `.env` sem internet. A segunda também consulta a sua conta no Stripe e mostra se ela já
pode receber cobranças (`charges_enabled`) e se o cadastro está completo (`details_submitted`).
As chaves nunca aparecem inteiras na saída. O comando devolve erro quando algo precisa ser corrigido.

Para o servidor de produção, use `.env.producao.example` como modelo. Ele já traz os campos obrigatórios.

## 0.0. Cartão normal ou cartão de teste?

O site só usa uma das duas formas de pagamento por vez. Quem decide é a chave do `.env`:

| Chave em `STRIPE_SECRET_KEY` | Modo | Cartão que funciona | Cobrança |
|---|---|---|---|
| `sk_test_...` | teste | cartões de teste (`4242 4242 4242 4242` etc.) | nenhuma |
| `sk_live_...` | real | cartão normal de qualquer pessoa | real, feita na conta bancária da sua empresa |

Em modo real, cartão de teste é recusado e cartão normal é cobrado de verdade. Por isso, a troca de modo é feita
só no servidor de produção, com a chave `sk_live_` da conta ativada. Sua máquina continua em modo de teste.

Dá para testar com cartão normal no seu próprio computador usando `sk_live_`? Tecnicamente sim, mas o cartão seria
cobrado de verdade. Não recomendo: teste no servidor, com valor pequeno, e estorne pelo painel depois.

## 0.1. O que muda no projeto para o modo real

Resposta objetiva: **nenhuma alteração de código é obrigatória.** O site já muda sozinho quando a chave é `sk_live_`
e `APP_ENV=producao`. O que você precisa mudar são a configuração do servidor e o conteúdo da loja.

**Configuração (`.env` do servidor, nunca o da sua máquina):**

| Variável | Teste (sua máquina) | Real (servidor) |
|---|---|---|
| `APP_ENV` | `desenvolvimento` | `producao` |
| `SECRET_KEY` | uma chave sua | uma chave nova, gerada no servidor |
| `SITE_URL` | vazio | `https://seu-dominio.com` |
| `STRIPE_SECRET_KEY` | `sk_test_...` | `sk_live_...` (conta de produção) |
| `STRIPE_WEBHOOK_SECRET` | `whsec_` do `configurar_webhook.py` | `whsec_` do endpoint de produção |
| `CARREGAR_CATALOGO_DEMO` | vazio (cria as ilustrações) | `0` (não cria) |

**O que acontece sozinho em produção:**
- a faixa "Modo de teste" e o painel de cartões de teste somem;
- o cookie de login só trafega por HTTPS;
- o `python run.py` desliga o modo de depuração;
- o site se recusa a iniciar sem `SECRET_KEY` própria e sem `SITE_URL` em HTTPS;
- o verificador (`python verificar_configuracao.py --online`) aponta conta não ativada e chave de teste em produção;
- os horários dos pedidos aparecem em Brasília, conforme `FUSO_HORARIO`.

**Conteúdo da loja (obrigatório):**
- as ilustrações de exemplo não devem ser vendidas. Com `CARREGAR_CATALOGO_DEMO=0`, elas não são criadas;
- cadastre as fotos reais, que devem ser suas ou ter licença para venda:
  ```powershell
  python gerenciar_catalogo.py adicionar --titulo "..." --lugar "..." --estado "..." --preco "89,90" --imagem "C:\fotos\arquivo.jpg" --destaque
  ```
- revise os textos de lugares e descrições.

**Servidor e Stripe:**
- hospedagem com HTTPS e domínio (seção 3);
- iniciar com Waitress, não com `python run.py` (seção 4.5);
- conta Stripe ativada, com `charges_enabled` verdadeiro no `--online`;
- endpoint de webhook de produção com os quatro eventos (seção 4.3).

**Operação:**
- backup de `instance/mostruario.db` (é o banco com pedidos e clientes);
- termos de uso, política de reembolso e um canal de atendimento;
- estornos e notas fiscais são feitos pelo painel do Stripe e pelo seu sistema contábil.

## 1. Modo de teste x modo real

O que decide se a cobrança é real é a **chave secreta** do Stripe, não o cartão.

| | Modo de teste | Modo real (produção) |
|---|---|---|
| Chave | `sk_test_...` | `sk_live_...` |
| Cobrança | nenhuma | real, na conta bancária da sua empresa |
| Cartões aceitos | cartões de teste (`4242 4242 4242 4242` etc.) | cartões reais. Cartões de teste não funcionam |
| Aviso no site | faixa "Modo de teste" no topo | nenhuma faixa |

Enquanto o `.env` tiver `sk_test_`, o site está em modo de teste. Isso é o esperado.
Com chave de teste, nenhuma cobrança é feita. A documentação do Stripe pede que cartão real não seja usado em testes.

## 2. Por que não dá para vender de verdade rodando no seu computador

Para receber pagamentos reais o site precisa ser acessível pela internet:

- o cliente volta do Stripe para o endereço do site (`SITE_URL`). Um endereço como `127.0.0.1` só existe no seu computador;
- o Stripe envia o webhook para uma URL pública. A documentação do Stripe diz que os endpoints registrados devem ser
  **URLs públicas em HTTPS**. Para `localhost`, o Stripe recomenda o `stripe listen` ou um túnel, e isso serve só para testes.

Por isso, em produção o site precisa estar publicado em um servidor com domínio e HTTPS.

## 3. O que você precisa ter

1. **Conta Stripe ativada**: dados da empresa, documentos e conta bancária, preenchidos no painel do Stripe.
2. **Um domínio**, por exemplo `loja.exemplo.com`.
3. **Hospedagem com HTTPS**. Algumas opções:
   - serviços que já entregam HTTPS (Render, Railway, Fly.io ou similar), com o projeto publicado a partir do repositório;
   - um servidor próprio (VPS) com Linux, Waitress e um proxy como Nginx ou Caddy, que gerencia o certificado HTTPS.
   Escolher e contratar a hospedagem é uma decisão sua. O projeto roda em qualquer uma delas.
4. **Chave `sk_live_` e segredo do webhook de produção** (passos 4 e 5 abaixo).

## 4. Passo a passo

### 4.1. Ative a conta no Stripe
Preencha no painel os dados da empresa, os documentos e a conta bancária que vai receber os valores.

### 4.2. Pegue a chave de produção
No painel do Stripe, desligue o modo de teste e vá em **Desenvolvedores > Chaves de API**.
Copie a chave secreta, que começa com `sk_live_`. Nunca envie essa chave por chat, e-mail ou código.

### 4.3. Crie o endpoint de webhook de produção
Com o modo de teste desligado, em **Desenvolvedores > Webhooks**, crie um endpoint:
- URL: `https://SEU-DOMINIO/stripe/webhook`
- eventos:
  - `checkout.session.completed`
  - `checkout.session.async_payment_succeeded`
  - `checkout.session.async_payment_failed`
  - `checkout.session.expired`

Copie o segredo `whsec_...` que aparece nesse endpoint. Ele é diferente do segredo do `stripe listen`.

### 4.4. Configure o servidor

No arquivo `.env` do servidor (nunca no seu repositório público):

```
APP_ENV=producao
SECRET_KEY=uma-chave-longa-e-aleatoria-de-pelo-menos-32-caracteres
SITE_URL=https://SEU-DOMINIO
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_... (o do endpoint de produção)
```

Com `APP_ENV=producao`, o site se recusa a iniciar se faltar `SECRET_KEY` própria ou se `SITE_URL` não for `https://`.
Isso é proposital: evita pedidos com endereço errado e cookies de login sem HTTPS.

### 4.5. Rode com o servidor de produção

Não use `python run.py` em produção. Ele é o servidor de desenvolvimento, e o próprio Flask avisa disso.
Use o Waitress, que já está no `requirements.txt`:

```powershell
waitress-serve --host=0.0.0.0 --port=8000 --call app:create_app
```

No servidor, o Waitress fica na porta interna `8000`. O proxy HTTPS (Nginx, Caddy ou o próprio painel da hospedagem)
recebe o tráfego em `https://SEU-DOMINIO` e repassa para essa porta.

### 4.6. Confira antes de vender

1. O endereço `https://SEU-DOMINIO` abre com cadeado e sem a faixa "Modo de teste".
2. No painel do endpoint de produção, use a opção de enviar um evento de teste. O endpoint deve responder 200.
3. Faça uma compra real de valor baixo, por exemplo uma foto de R$ 7,90, e confira:
   - o pedido aparece como "Pago" em **Meus pedidos**;
   - o download funciona;
   - o pagamento aparece no painel do Stripe, no modo real.
4. Estorne essa compra pelo painel do Stripe. O estorno é feito lá, o site ainda não faz isso sozinho.

## 5. Checklist

- [ ] `python verificar_configuracao.py --online` sem erros, com `charges_enabled` verdadeiro
- [ ] Conta Stripe ativada, com dados da empresa e conta bancária
- [ ] Domínio apontando para o servidor, com HTTPS funcionando
- [ ] `.env` de produção com `APP_ENV=producao`, `SECRET_KEY` própria, `SITE_URL=https://...`, `sk_live_` e `whsec_` de produção
- [ ] Endpoint de webhook de produção criado, com os 4 eventos
- [ ] Servidor rodando com Waitress, não com `python run.py`
- [ ] Teste de compra real de valor baixo e estorno feito
- [ ] Termos de uso, política de reembolso e canal de atendimento publicados
- [ ] Backup do banco `instance/mostruario.db` agendado
- [ ] `.env` fora de qualquer repositório público

## 6. Limites deste projeto

- Não há tela administrativa. Pedidos "Em análise" são conferidos pelo painel do Stripe e pelo log do servidor.
- Estornos, nota fiscal e e-mail de confirmação não são automáticos.
- Pix e boleto aparecem no checkout somente se estiverem habilitados na sua conta Stripe.
