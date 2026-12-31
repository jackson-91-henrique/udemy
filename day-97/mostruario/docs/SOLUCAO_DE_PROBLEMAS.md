# Solução de problemas (Windows + PowerShell)

## A. Erro de biblioteca ao rodar `python -m pytest` ou `python run.py`

### A1. `TypeError: descriptor '__getitem__' requires a 'typing.Union' object`

**Causa:** a versão do SQLAlchemy instalada não é compatível com o Python 3.14. A versão 2.0.36 tem esse problema.
O projeto atual usa `SQLAlchemy==2.0.59`.

**Como verificar qual versão está sendo usada:** no PowerShell, dentro da pasta do projeto:

```powershell
Select-String -Path requirements.txt -Pattern "SQLAlchemy"
```

O resultado precisa mostrar `SQLAlchemy==2.0.59`. Se mostrar `2.0.36`, a pasta ainda tem o `requirements.txt`
antigo: extraia de novo o ZIP mais recente com o bloco de extração (veja o README) e recrie o ambiente.

Se aparecer `Collecting SQLAlchemy==2.0.36` ao instalar, a pasta está com o arquivo antigo.

### A2. `deactivate` não é reconhecido

Não é um erro do projeto. Esse comando só existe quando um ambiente virtual já está ativo na janela.
Em uma janela nova ele não existe, e você pode ignorá-lo.

### A3. Recriar o ambiente virtual do zero

Use sempre que aparecer erro de biblioteca. O `.env` não é apagado.

```powershell
Remove-Item -Recurse -Force .\venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest
```

## B. Configuração (`.env`)

### B1. Uma chave do `.env` parece ignorada

O Bloco de Notas pode salvar o arquivo com um marcador invisível no início (BOM). O projeto já trata isso.
Se o problema continuar, abra o `.env` no Bloco de Notas e salve com **Arquivo > Salvar como**, escolhendo a codificação **UTF-8**.

### B2. `UnicodeDecodeError` ao iniciar

O `.env` foi salvo em ANSI com acento. O projeto aceita ANSI automaticamente. Se o erro continuar, apague os acentos dos comentários.

### B3. `RuntimeError: Em producao, defina uma SECRET_KEY propria`

Você definiu `APP_ENV=producao` sem trocar a `SECRET_KEY`. Coloque uma chave longa e aleatória no `.env`.
Para desenvolvimento, deixe `APP_ENV=desenvolvimento` ou remova a linha.

### B4. "Os pagamentos ainda não estão configurados"

A chave `STRIPE_SECRET_KEY` está vazia, é o texto de exemplo ou não começa com `sk_`. Cole a chave completa do painel do Stripe.

## C. PowerShell

### C1. `O termo 'python' não é reconhecido`

Use `py` para criar o ambiente (`py -m venv venv`). Depois de ativar o `venv`, `python` passa a funcionar.

### C2. `A execução de scripts foi desabilitada neste sistema`

Rode, na mesma janela:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Repita em cada janela nova.

## D. Site e páginas

### D1. `TemplateNotFound`

A pasta de páginas precisa se chamar `templates` (plural), dentro de `app`. Confira se existe `app\templates\base.html`.

### D2. A porta 5000 já está em uso

Feche o outro programa, ou troque a porta no fim de `run.py`, por exemplo `app.run(debug=True, port=5001)`.

### D3. Quero começar com dados limpos

```powershell
Remove-Item -Path .\instance\mostruario.db -ErrorAction SilentlyContinue
```

## E. Pagamentos

### E0. "Invalid API Key provided" ao rodar o teste contra o Stripe

O `.env` ainda tem o texto de exemplo, ou a chave foi colada incompleta ou com espaço. Confira no PowerShell:

```powershell
Select-String -Path .env -Pattern "STRIPE_SECRET_KEY"
```

A linha precisa começar com `sk_test_` seguido de muitos caracteres. Se aparecer `cole_sua_chave_aqui`, cole a chave completa.
Na versão 4, o site reconhece o texto de exemplo e mostra "Os pagamentos ainda não estão configurados" em vez de chamar o Stripe.

### E8. "Keys for idempotent requests can only be used with the same parameters"

Versão antiga do projeto. A versão 4 não envia mais uma chave de idempotência manual. Extraia o ZIP mais recente.

### E9. Simulador mostra "Assinatura inválida" (400) depois de editar o `.env`

O site lê o `.env` só quando inicia. Se você mudou o `STRIPE_WEBHOOK_SECRET` e não reiniciou o site,
ele continua com o segredo antigo. Pare o site com `Ctrl + C`, rode `python run.py` de novo e repita o simulador.

### E13. Webhook responde "Webhook não configurado corretamente" (500)

O `STRIPE_WEBHOOK_SECRET` está vazio, ou tem a chave publicável (`pk_`), ou não começa com `whsec_`.
Rode `python verificar_configuracao.py`, que mostra qual linha está errada. Depois, pegue o `whsec_` no `stripe listen`,
cole no `.env` e reinicie o site.

### E14. Uma chave ou uma linha do `.env` parece "sumir"

Linhas de texto solto (sem `NOME=valor`) são ignoradas pelo site, sem travar nada. O verificador lista essas linhas
com o número. Apague a linha ou coloque `#` na frente. Chaves coladas sem o nome da variável também são listadas (mascaradas).

### E15. O site inicia, mas a faixa "Modo de teste" não aparece ou aparece no lugar errado

Na versão 5 a faixa ocupa a largura da página. Se ainda estiver estreita, atualize a página com Ctrl + F5 (cache do navegador).

### E10. Faixa "Modo de teste" aparece no site

É o esperado com chave `sk_test_`. Para vender de verdade, veja `docs/PRODUCAO.md`.

### E11. "ATENCAO: chave de PRODUCAO (sk_live_) em ambiente de desenvolvimento"

Você colocou a chave real no `.env` de uma máquina de teste. Troque por `sk_test_` agora, porque qualquer
compra feita no site pode ser cobrada de verdade. Depois, confira no painel do Stripe se houve cobrança.

### E12. `RuntimeError` ao iniciar em produção

Com `APP_ENV=producao`, o site exige `SECRET_KEY` própria e `SITE_URL` começando com `https://`.
A mensagem do erro diz qual dos dois está faltando.

### E1. "Não foi possível iniciar o pagamento"

Veja o erro no terminal onde o `python run.py` está rodando. Causas comuns:
- chave copiada com espaço no início ou no fim;
- chave de outra conta, ou desativada;
- sem internet no momento da compra.

### E2. O pagamento foi feito, mas o pedido continua "Aguardando pagamento"

1. Confira se o `stripe listen` está aberto na outra janela, e se o `STRIPE_WEBHOOK_SECRET` do `.env` é o segredo que ele mostrou.
2. Reinicie o `python run.py` depois de alterar o `.env`.
3. Aguarde alguns segundos e atualize **Meus pedidos**. A confirmação chega pelo webhook.
4. Procure no terminal as linhas `Webhook recusado` ou `Falha ao processar`.

### E3. O pedido ficou "Em análise"

O valor, a moeda ou o pedido confirmados pelo Stripe não batem com os do site. Nada é liberado automaticamente.
O motivo fica registrado na coluna `review_note` da tabela `orders` e no terminal (linha `enviado para análise`).
Confira o pagamento no painel do Stripe antes de decidir.

### E4. Webhook responde "Assinatura inválida" (400)

O `STRIPE_WEBHOOK_SECRET` do `.env` não é o segredo do endpoint que está enviando os eventos.
No teste local, copie de novo o `whsec_...` que o `stripe listen` mostra ao iniciar.

### E5. Webhook responde "Webhook não configurado" (500)

Falta `STRIPE_WEBHOOK_SECRET` no `.env`.

### E6. `simular_pagamento.py`: "Não consegui conectar"

O site não está rodando. Abra outra janela e rode `python run.py` antes do simulador.

### E7. `simular_pagamento.py`: "não roda com chave de produção"

Por segurança, o simulador não aceita chave `sk_live_`. Use a chave de teste no `.env`.

## F. Ferramentas

### F1. `stripe` não é reconhecido

O Stripe CLI não está instalado. Instale com `winget install Stripe.StripeCLI`, feche o PowerShell e abra de novo.
Veja `docs/STRIPE.md`.

### F2. `stripe` não é reconhecido logo depois do `winget install`

As janelas do PowerShell abertas antes da instalação não conhecem o programa novo. Feche **todas** as janelas
e abra uma nova. Se não quiser fechar, veja o comando de atualização do `Path` em `docs/STRIPE.md`, seção 2.

### F3. `waitress-serve` não é reconhecido

O `venv` foi criado antes da versão 4. Recrie o ambiente (seção A3) para instalar o Waitress.

## G. Casos reais desta rodada

### G1. `stripe` não é reconhecido, mesmo depois do `winget install`

O terminal do PyCharm guarda a lista de programas quando o PyCharm abre. Feche o **PyCharm inteiro** e abra de novo.
Se ainda não funcionar, veja a seção 2 de `docs/STRIPE.md`.

### G2. A chave publicável (`pk_`) está no `STRIPE_WEBHOOK_SECRET`

O verificador mostra `[ERRO] STRIPE_WEBHOOK_SECRET`. Apague o valor e deixe a linha vazia:
`STRIPE_WEBHOOK_SECRET=`. Os cartões de teste funcionam sem o webhook. Para o webhook, use o `whsec_` do `stripe listen`.

### G3. `--online` mostra `[ERRO] Conta Stripe: cadastro incompleto` com a chave de teste

Isso foi corrigido na versão 6. Na conta de **teste**, esses pontos viram aviso, porque os cartões de teste funcionam mesmo sem a ativação.
Esses erros só valem para a chave real (`sk_live_`).

### G4. O simulador diz `Não consegui conectar`

O site não está rodando. O `python run.py` ocupa a janela até você pressionar `Ctrl + C`. Abra **outra** aba ou janela,
rode `python run.py` nela, deixe aberta e só então rode `python simular_pagamento.py --todos` em outra.

### G5. O cartão comum é recusado

No modo de teste, só funcionam os cartões de teste do Stripe. Isso é o esperado. Use os números do painel **Cartões de teste**
no carrinho. Cartão real só funciona no modo real (`docs/PRODUCAO.md`).

### G6. O simulador diz `Defina STRIPE_WEBHOOK_SECRET no .env`

O simulador usa o segredo do webhook. Sem ele, não há como assinar os eventos. Para testar cartões, isso não é necessário.
Para o simulador, use o `whsec_` do `stripe listen`.

### G7. A compra não avança e aparece `Não foi possível iniciar o pagamento`

Veja o terminal onde o `python run.py` está rodando. As causas mais comuns são falta de internet no momento da compra,
ou uma chave `STRIPE_SECRET_KEY` que não é a chave secreta completa.


## H. Casos desta rodada (stripe e .env)

### H1. `stripe` não é reconhecido, mesmo depois do `winget install`

Causa: a janela ou o PyCharm foram abertos antes da instalação, e não enxergam o programa novo.
Use `python configurar_webhook.py`, que encontra o programa sem depender do PATH. Ou feche o PyCharm inteiro e abra de novo.
Detalhes em `docs/STRIPE.md`, seção 3.

### H2. Dois comandos falharam e tentar de novo falhou também

Eles dependem do mesmo `stripe` no PATH, então repetir não resolve. Mude a forma (H1), e não o comando.

### H3. `[AVISO] Chave publicável no arquivo: linha N`

Há uma linha com `pk_` no `.env`, mesmo comentada. Apague a linha inteira. A chave publicável não serve aqui, e uma chave
deixada no arquivo pode acabar em um backup ou em um print.

### H4. `[AVISO] SECRET_KEY: usando o valor padrão`

O `.env` ainda tem o texto de modelo. Gere uma chave com:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Cole o resultado na linha `SECRET_KEY=` e salve.

### H5. `Pronto para testar com os cartões de teste` não aparece

Há um erro na configuração. Corrija a linha indicada como `[ERRO]` pelo verificador.

### H6. Erro `Configuracao - STRIPE_WEBHOOK_SECRET` ao iniciar o site

O webhook está vazio ou com `pk_`. Para testar cartões, deixe vazio: é só um aviso. Para o webhook, rode `python configurar_webhook.py`.


## I. Casos desta rodada (horário e webhook)

### I1. A data do pedido está três horas diferente do relógio

Os pedidos são gravados em UTC. Na versão 8, o site mostra o horário de Brasília (`FUSO_HORARIO`, padrão `America/Sao_Paulo`).
Se a diferença continuar depois de atualizar o ZIP, rode `.\instalar.bat` na pasta do projeto (recria o venv e instala o
`requirements.txt`), porque a versão 8 usa o pacote `tzdata`, que traz a base de fusos horários do Windows.

### I2. Depois do `--login`, nada acontece

O Stripe CLI está esperando você pressionar Enter. Quando aparecer `Press enter to open the browser`, pressione Enter
na mesma janela. Se a janela estiver fechada, rode o `--login` de novo.

### I3. `configurar_webhook.py` diz que não conseguiu pegar o segredo

A resposta do programa aparece logo abaixo da mensagem. Se falar em login, rode `python configurar_webhook.py --login`.
Se falar em outra coisa, mande a resposta completa.

### I4. O site não inicia: `FUSO_HORARIO inválido: America/Sao_Paulo` ou `No module named 'tzdata'`

O nome do fuso está certo. Falta a biblioteca `tzdata`, que o Windows não traz. Ela entrou no `requirements.txt` depois que
o seu venv foi criado, então o venv antigo não a tem. A VPN não tem relação com isso: o fuso vem do pacote instalado no
seu computador, não da internet.

Solução: na pasta do projeto, rode `.\instalar.bat`. Ele apaga o venv antigo, cria um novo e instala tudo do
`requirements.txt`. Depois, `.\venv\Scripts\Activate.ps1` e `python run.py`.

Se o venv estiver em uso (PyCharm ou outro terminal), feche-o antes, porque o Windows não apaga a pasta enquanto ela está aberta.

O `verificar_configuracao.py` também mostra a linha `FUSO_HORARIO`. Se ela aparecer como `[ERRO]`, o problema é esse mesmo.

### I5. Quem cria o `instance\mostruario.db`?

Não precisa criar à mão. O `instalar.bat` (passo 5) cria o banco se ele não existir, e o `python run.py` também cria
na primeira vez que o site inicia. O banco vem com o catálogo de exemplo (8 fotos). Se o banco já existir, ele não é alterado.
Para começar do zero, apague o arquivo com `Remove-Item .\instance\mostruario.db` antes de rodar (isso apaga os pedidos de teste).

