# Mostruário Moderno

Loja de fotografias de natureza feita com Flask, SQLAlchemy e Stripe Checkout.

## O que o projeto tem

- Catálogo com filtro por lugar e página de detalhes de cada foto.
- Carrinho guardado na sessão, atualizado sem recarregar a página.
- Cadastro, login e área "Meus pedidos".
- Pagamento pelo Stripe Checkout, com conferência de valor, moeda e pedido.
- Painel de **cartões de teste** no carrinho (só no modo de teste).
- Confirmação pelo webhook (opcional), com assinatura verificada e eventos processados uma única vez.
- Download da foto somente depois do pagamento confirmado.
- Cadastro de fotos reais pela linha de comando.
- Testes automatizados e simulador de pagamento sem cartão.

Versões de Python testadas: 3.10, 3.12, 3.13 e 3.14.

As datas dos pedidos aparecem no horário de Brasília (`FUSO_HORARIO`, padrão `America/Sao_Paulo`). O banco guarda em UTC.

## Início rápido (Windows PowerShell)

O ZIP traz o `.env` já com a **chave de teste** do Stripe. O `venv` não vem no ZIP: o `instalar.bat` cria o ambiente do zero.

### 1. Instalar (na primeira vez, e de novo sempre que trocar o ZIP)

Na pasta do projeto:

```powershell
.\instalar.bat
```

O instalador apaga o `venv` antigo, cria um novo, instala o `requirements.txt` (com `stripe` e `tzdata`), testa o fuso de Brasília, cria o banco `instance\mostruario.db` se ele ainda não existir e verifica o `.env`.

### 2. Webhook (opcional)

Abra uma janela do PowerShell, deixe-a aberta e rode:

```powershell
.\venv\Scripts\Activate.ps1
python configurar_webhook.py --login
python configurar_webhook.py
```

- `--login` é só na primeira vez. Quando aparecer `Press enter to open the browser`, pressione Enter **nessa mesma janela**, confirme o código no navegador e volte.
- `configurar_webhook.py` pega o segredo `whsec_`, grava no `.env` e fica ouvindo os eventos do Stripe. Não precisa rodar `stripe login` nem `stripe listen` à parte: ele faz os dois.
- Faça esta janela **antes** do site: o site lê o `.env` quando inicia.

### 3. Site

Em outra janela do PowerShell, na pasta do projeto:

```powershell
.\venv\Scripts\Activate.ps1
python verificar_configuracao.py
python run.py
```

Deixe esta janela aberta. Para parar, `Ctrl + C`.

Depois, compre no navegador em http://127.0.0.1:5000: adicione uma foto ao carrinho, copie um **Cartão de teste** do painel e clique em **Finalizar compra**.

Se algo não funcionar, veja `docs/SOLUCAO_DE_PROBLEMAS.md`.

### Servidor de produção (para testar desempenho)

`python run.py` é o servidor de desenvolvimento, que reinicia sozinho ao salvar arquivos. Para ver o desempenho com o servidor usado em produção (Waitress), rode no lugar de `python run.py`:

```powershell
waitress-serve --host=127.0.0.1 --port=5000 --call app:create_app
```

As chaves e o modo continuam os mesmos: com `sk_test_`, nenhuma cobrança real é feita.

### Banco de dados

O banco `instance\mostruario.db` é criado pelo `instalar.bat` e, se faltar, na primeira vez que o site inicia. Ele vem com o catálogo de exemplo (8 fotos). Para começar do zero, apague o banco antes de rodar (isso apaga os pedidos de teste):

```powershell
Remove-Item .\instance\mostruario.db
python run.py
```

## Cartões de teste

| Número | Resultado |
|---|---|
| `4242 4242 4242 4242` | Aprovado. Pedido "Pago" e download liberado |
| `4000 0007 6000 0002` | Aprovado (Visa emitido no Brasil) |
| `4000 0000 0000 9995` | Recusado por saldo insuficiente. Você pode tentar outro cartão |
| `4000 0025 0000 3155` | Pede autenticação 3D Secure. Confirme na tela de teste e o pedido vira "Pago" |

Validade: qualquer data futura. CVC: `123`. Cartão comum não funciona no modo de teste.

## Modo de teste x modo real

Enquanto o `.env` tiver `STRIPE_SECRET_KEY=sk_test_...`, o site está em **modo de teste**: a faixa "Modo de teste" aparece no topo e nenhuma cobrança real é feita. Isso é o esperado para desenvolvimento. A chave `sk_live_` (cobrança real) não fica neste projeto; ela só é usada no servidor de produção, como explicado em `docs/PRODUCAO.md`.

## Fotos reais

Para vender fotos suas, cadastre-as pela linha de comando (a imagem é copiada para `app\static\fotos`):

```powershell
python gerenciar_catalogo.py adicionar --titulo "Vale do Pati ao amanhecer" --lugar "Chapada Diamantina" --estado "Bahia" --preco "89,90" --imagem "C:\fotos\vale.jpg" --destaque
python gerenciar_catalogo.py listar
```

## Documentação

- `docs/PAGAMENTOS.md`: como testar com os cartões de teste.
- `docs/STRIPE.md`: quais chaves usar, Stripe CLI e webhook.
- `docs/PRODUCAO.md`: o que muda para receber pagamentos reais e como publicar.
- `docs/ESTRUTURA.md`: o que cada pasta e arquivo faz.
- `docs/SOLUCAO_DE_PROBLEMAS.md`: erros comuns no Windows e como resolver.
- `docs/CORRECOES_v9.md`: o que mudou nesta versão.

## Testes

```powershell
python -m pytest
```

O resultado esperado é `153 passed, 1 skipped`. O teste pulado fala com a API real do Stripe e só roda com `RUN_STRIPE_TESTS=1`.



passos do mostruário para rodar projeto simples

no arquivo
.env
deve por as chaves sua quais 

SECRET_KEY=
e
STRIPE_SECRET_KEY=


sera teste para real 

Para isso, o docs/PRODUCAO.md pede: chave sk_live_ de uma conta Stripe com cadastro e ativação concluídos, site publicado com HTTPS, APP_ENV=producao, SECRET_KEY própria, SITE_URL=https://..., um webhook de produção com seu próprio whsec_ e o Waitress no servidor.



Janela 1: recriar o venv e preparar o projeto

Abra um PowerShell novo e feche o PyCharm ou outros terminais que usam o venv.

powershell
cd "C:\dev\codigo\udemy\day-97\mostruario"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
Remove-Item -Recurse -Force .\venv -ErrorAction SilentlyContinue
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -c "import zoneinfo; print(zoneinfo.ZoneInfo('America/Sao_Paulo'))"
python -c "from app import create_app; create_app(); print('Banco OK')"
python verificar_configuracao.py

Se preferir um comando só, .\instalar.bat faz os mesmos passos.

Janela 2: webhook (deixe esta janela aberta)

powershell
cd "C:\dev\codigo\udemy\day-97\mostruario"
.\venv\Scripts\Activate.ps1
stripe --version
python configurar_webhook.py --login
python configurar_webhook.py

Quando aparecer Press enter to open the browser, pressione Enter e confirme o código no navegador. Se stripe --version não for reconhecido nesta janela, tudo bem: o configurar_webhook.py encontra o programa sozinho.

Janela 3: site (rode depois da janela 2)

O site lê o .env ao iniciar, então a janela 2 precisa ter gravado o segredo antes.

powershell
cd "C:\dev\codigo\udemy\day-97\mostruario"
.\venv\Scripts\Activate.ps1
python run.py

Depois, abra http://127.0.0.1:5000 e compre com um cartão de teste.

Para testar o desempenho com o Waitress, rode no lugar do run.py, sem os dois ao mesmo tempo:

powershell
waitress-serve --host=127.0.0.1 --port=5000 --call app:create_app

