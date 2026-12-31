# Estrutura do projeto

```
mostruario/
├── app/                    Código da aplicação (pacote Python)
│   ├── __init__.py         Fábrica create_app(): configura banco, login, CSRF e rotas
│   ├── config.py           Configurações; lê o arquivo .env
│   ├── extensions.py       Objetos db, login_manager e csrf criados uma vez
│   ├── models.py           Tabelas: users, places, photos, orders, order_items, stripe_events
│   ├── forms.py            Formulários de cadastro e login (com validação)
│   ├── cart.py             Carrinho guardado na sessão do navegador
│   ├── payments.py         Integração com o Stripe Checkout: sessão, conferência e webhook
│   ├── simulacao.py       Gera eventos do Stripe assinados (usado pelos testes e pelo simulador)
│   ├── diagnostico.py     Confere o .env: chave no lugar errado, linhas soltas, segredo do webhook
│   ├── stripe_cli.py      Acha o stripe.exe mesmo com PATH antigo e grava o whsec_ no .env
│   ├── catalogo.py        Cadastro de fotos reais (usado por gerenciar_catalogo.py)
│   ├── seed.py             Lugares e fotos de exemplo
│   ├── utils.py            Formatação de preço e validação de redirecionamentos
│   ├── api/                API JSON (JavaScript usa para o carrinho)
│   │   ├── __init__.py     Blueprint "api", prefixo /api
│   │   └── routes.py
│   ├── web/                Páginas HTML
│   │   ├── __init__.py     Blueprint "web"
│   │   └── routes.py       Catálogo, carrinho, checkout, conta e login
│   ├── templates/          Páginas HTML (Jinja2)
│   │   ├── base.html       Cabeçalho, rodapé e mensagens
│   │   ├── _macros.html    Peças reutilizadas: campo de formulário e item do catálogo
│   │   └── ...             Uma página por rota
│   └── static/             Arquivos servidos diretamente
│       ├── css/            Estilo do site
│       ├── js/             Carrinho sem recarregar a página
│       ├── img/            Logotipo e imagens do layout
│       ├── favicon/        Ícone da aba do navegador
│       └── fotos/          Fotos à venda (uma por produto)
├── docs/                   Documentação (pagamentos, produção, Stripe e solução de problemas)
├── instance/               Dados locais (banco SQLite mostruario.db é criado aqui)
├── tests/                  Testes automatizados com pytest
├── simular_pagamento.py    Simula pagamentos no site rodando, sem cartão
├── verificar_configuracao.py  Confere o .env antes de testar ou publicar (--online consulta o Stripe)
├── configurar_webhook.py   Conecta o site ao Stripe e grava o segredo whsec_ (--login na primeira vez)
├── gerenciar_catalogo.py   Cadastra e lista as fotos à venda
├── instalar.bat            Apaga o venv antigo, cria um novo e instala o requirements.txt (Windows)
├── venv/                   Ambiente virtual (criado pelo instalar.bat; não vai no ZIP)
├── .env                    Suas chaves secretas (criado a partir de .env.example)
├── .env.producao.example   Modelo para o servidor de produção
├── requirements.txt        Bibliotecas e versões testadas
├── pytest.ini              Configuração dos testes
└── run.py                  Ponto de entrada: python run.py
```

## Por que "templates" e não "template"

O Flask procura a pasta de páginas com o nome `templates` por padrão. Com o nome
no singular, a página não seria encontrada e apareceria o erro
`TemplateNotFound`. Por isso a pasta foi mantida no plural.

## Como trocar as ilustrações por fotos reais

1. Coloque suas fotos em `app\static\fotos\`, por exemplo `vale-do-pati-amanhecer.jpg`.
2. Em `app\seed.py`, troque `.svg` por `.jpg` na linha `image=f"fotos/{dados['slug']}.svg"`.
3. Apague o banco para recriar os dados: `Remove-Item .\instance\mostruario.db`.
4. Rode `python run.py` novamente.

Recomendação: use imagens de pelo menos 2400 px de largura, em formato JPG,
e de sua autoria ou com licença que permita a venda.

## Fluxo de uma compra

1. O cliente adiciona fotos ao carrinho (guardado na sessão do navegador).
2. Ao finalizar, é exigido login. O sistema cria um pedido "pendente".
3. O cliente é levado à página segura do Stripe e paga.
4. Na volta, o site consulta o Stripe e marca o pedido como "pago".
5. O webhook faz a mesma confirmação em segundo plano, mesmo se o navegador fechar.
6. Com o pedido pago, o cliente baixa a foto em "Meus pedidos".
