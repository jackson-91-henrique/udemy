# Analyse space

Site sobre foguetes e lançamentos espaciais. Tem fichas técnicas de 14 modelos de foguete, 5.820 lançamentos de 1957 a 2026, pesquisa com filtros e a análise da corrida espacial em gráficos e tabelas.

Feito com Python, Flask e SQLite. Testado com Python 3.12 em Linux. Os comandos da seção de instalação são para o Windows PowerShell.

## O que tem no site

- **Início:** números da base, foguetes em operação e os últimos lançamentos.
- **Foguetes:** catálogo com ficha técnica de cada modelo, ilustração em proporção real e histórico nos dados.
- **Lançamentos:** busca por missão, foguete, organização ou local, com filtros de ano, resultado e modelo, e paginação.
- **Análise:** gráficos e tabelas que respondem às perguntas do enunciado do curso.
- **Sobre:** de onde vem cada dado, como as fontes foram combinadas e quais são as limitações.

## Estrutura do projeto

```
Analyse_space/
├── app/                   núcleo da aplicação
│   ├── data/              lancamentos.csv (base combinada, 5.820 lançamentos)
│   ├── __init__.py        create_app(): fábrica da aplicação
│   ├── catalogo.py        ficha técnica dos 14 modelos e regras para ligá-los aos lançamentos
│   ├── consultas.py       buscas no banco usadas pelas páginas e pela API
│   ├── espaco.py          leitura do CSV e cálculos da análise
│   ├── models.py          tabelas: modelos e lançamentos
│   ├── seed.py            carga inicial do banco a partir do CSV
│   ├── extensions.py      instância do SQLAlchemy
│   └── formatacao.py      números, datas e unidades no padrão brasileiro
├── api/                   API JSON, sob /api
├── web/                   páginas HTML
├── templates/             páginas Jinja2 (o Flask procura exatamente esse nome)
├── static/                arquivos públicos
│   ├── css/               style.css
│   ├── js/                main.js (menu) e analise.js (gráficos)
│   ├── fotos/foguetes/    ilustração SVG de cada modelo
│   ├── img/               logo.svg e hero-lancamento.svg (capa)
│   └── favicon.ico
├── docs/
│   ├── analise_espacial.md   respostas às perguntas do enunciado
│   ├── fontes/               dados originais, GCAT, tracker, licenças e relatório
│   ├── ferramentas/          scripts para reconstruir a base e gerar as ilustrações
│   └── notebook/             notebook original do curso (versão inicial)
├── instance/              banco SQLite, criado na primeira execução
├── tests/                 testes automatizados (pytest)
├── venv/                  ambiente virtual, criado pelos comandos abaixo (não vem no zip)
├── config.py              configurações
├── run.py                 ponto de entrada do site
├── requirements.txt       bibliotecas com versões fixas
└── pytest.ini             configuração dos testes
```

## Como rodar no Windows (PowerShell)

Execute os blocos na ordem. Cada bloco é uma etapa e pode ser copiado inteiro.

**Etapa 1: ir para a pasta do curso**

```powershell
cd C:\dev\codigo\udemy\day-99
```


**Etapa 3: entrar na pasta do projeto**

```powershell
cd .\Analyse_space
```

**Etapa 4: liberar a ativação da venv nesta janela**

Faça isso uma vez em cada janela do PowerShell. Não altera nada fora desta janela.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

**Etapa 5: criar o ambiente virtual**

```powershell
py -3 -m venv venv
```

Se o comando `py` não existir no seu computador, use `python -m venv venv`.

**Etapa 6: ativar o ambiente virtual**

Depois de ativar, o início da linha deve mostrar `(venv)`.

```powershell
.\venv\Scripts\Activate.ps1
```

**Etapa 7: instalar as bibliotecas**

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

**Etapa 8: rodar os testes**

```powershell
python -m pytest
```

**Etapa 9: iniciar o site**

```powershell
python run.py
```

Abra http://127.0.0.1:5000 no navegador. Para parar o site, volte ao PowerShell e pressione `Ctrl + C`.

Na primeira execução, o banco `instance\analyse_space.db` é criado e preenchido com os 14 modelos e os 5.820 lançamentos. Leva alguns segundos.

## Atualizar a base de lançamentos

A base é montada por um script que junta as três fontes. Para reconstruí-la com a venv ativa:

```powershell
python docs\ferramentas\construir_lancamentos.py
```

Depois apague o banco para que ele seja recarregado com os dados novos:

```powershell
Remove-Item .\instance\analyse_space.db
python run.py
```

## Trocar as ilustrações por fotos

As imagens dos foguetes são desenhos feitos por código, em proporção real entre altura e diâmetro. Para usar fotos:

1. Coloque a sua imagem em `static\fotos\foguetes` com o mesmo nome do modelo, por exemplo `falcon-9.jpg`.
2. Abra `app\seed.py` e troque a linha `imagem=f"foguetes/{dados['slug']}.svg"` pelo nome do novo arquivo, ou apague o banco e rode de novo.

Para regenerar as ilustrações, use `python docs\ferramentas\gerar_ilustracoes.py`. Para o favicon em `.ico`, o script precisa da biblioteca Pillow (`python -m pip install pillow`).

## Rotas da API

| Método | Rota | O que faz |
|---|---|---|
| GET | `/api/health` | Confirma que o serviço está no ar |
| GET | `/api/foguetes?status=` | Lista os foguetes com estatísticas. `status`: `Ativo`, `Em testes` ou `Aposentado` |
| GET | `/api/foguetes/<slug>` | Um foguete, com ficha e últimos 10 lançamentos |
| GET | `/api/lancamentos?q=&ano_inicio=&ano_fim=&resultado=&foguete=&organizacao=&pagina=&por_pagina=` | Pesquisa paginada. `resultado`: `sucesso` ou `falha` |
| GET | `/api/lancamentos/<id>` | Um lançamento |
| GET | `/api/organizacoes` | Organizações, da que mais lançou para a que menos lançou |
| GET | `/api/analise/resumo` | Todos os números usados na página de análise |

## Testes

```powershell
python -m pytest
```

Os 28 testes cobrem a leitura do CSV, os cálculos da análise, todas as rotas da API, as páginas do site e os arquivos estáticos.

## Fontes e licenças

- **Até 7/8/2020:** dados do curso, extraídos de nextspaceflight.com.
- **De 8/8/2020 a 31/12/2024:** catálogo GCAT, de Jonathan McDowell, licença CC-BY-4.0, espelho de 17/3/2026.
- **De 1/1/2025 a 27/12/2026:** LEO Launch Cost & Cadence Index, de Jackson Pope, licença MIT, que usa o GCAT.

Os detalhes estão em `docs/fontes/LEIA-ME.md` e na página Sobre do site.

## Limitações

- **Contagens diferentes por período.** Os dados originais incluem voos suborbitais e testes. Os dados novos contam só lançamentos orbitais. Por isso a taxa de falhas dos anos 2020 não deve ser comparada diretamente com décadas anteriores.
- **Preços.** Só os dados originais têm preço. A série de preços termina em agosto de 2020.
- **Ficha técnica.** Os valores são aproximados. Quando não há um valor confiável, aparece um traço. Confira nas fontes oficiais antes de usar em trabalho formal.
- **Segurança.** Não há login nem proteção CSRF, porque o site é só de consulta. Para publicar na internet, use um servidor de produção no lugar do `python run.py`.



reabrir o site 

cd C:\dev\codigo\udemy\day-99\Analyse_space

.\venv\Scripts\Activate.ps1

python run.py