# Guia do Scraper

Este guia explica como instalar, executar e entender o projeto no Windows, usando o PowerShell.

## 1. Pré-requisitos

- Windows 10 ou 11 com PowerShell.
- Python 3.10 ou superior (testado com 3.12). Baixe em [python.org](https://www.python.org/downloads/) e marque a opção **Add python.exe to PATH** durante a instalação.
- Conexão com a internet, necessária apenas para a raspagem.

## 2. Estrutura de pastas

```
scraper/
├── app/                  Núcleo da aplicação
│   ├── __init__.py       create_app(): monta o Flask
│   ├── scraper.py        Coleta: lê o HTML e percorre categorias e páginas
│   ├── exporter.py       Grava e lê os arquivos CSV
│   ├── analysis.py       Filtros, ordenação e estatísticas
│   └── utils.py          Funções auxiliares
├── api/                  Endpoints JSON (prefixo /api)
│   └── routes.py
├── web/                  Páginas do site
│   └── routes.py
├── template/             Templates HTML (Jinja2)
├── static/               Arquivos públicos
│   ├── css/              Estilos
│   ├── js/               Comportamento do site
│   ├── img/              Imagens do layout (logotipo)
│   ├── fotos/            Imagens de apoio (capa padrão)
│   └── favicon/          Ícone da aba do navegador
├── docs/                 Documentação (este guia)
├── instance/             Dados gerados localmente
│   └── exports/          CSVs da raspagem
├── tests/                Testes automatizados (pytest)
├── venv/                 Ambiente virtual (você cria; não vem no zip)
├── config.py             Configurações e caminhos
├── run.py                Inicia o site
├── scrape.py             Raspagem pelo terminal
├── requirements.txt      Dependências
├── pytest.ini            Configuração dos testes
└── README.md
```

A pasta de templates se chama `template` (sem o "s"), como foi pedido. O Flask procura `templates` por padrão, por isso o caminho é definido de forma explícita em `app/__init__.py`.

## 3. Instalação e execução

Cada bloco abaixo pode ser copiado inteiro e colado no PowerShell, na ordem.

### Bloco 1: preparar o ambiente (faça uma vez)

```powershell
# Permite ativar o ambiente virtual neste usuário
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force

# Extrai o projeto na pasta correta (ajuste o caminho se o zip estiver em outra pasta)
Expand-Archive -Path "$env:USERPROFILE\Downloads\scraper.zip" -DestinationPath "C:\dev\codigo\udemy\day-93\scraper" -Force

# Entra na pasta do projeto
cd "C:\dev\codigo\udemy\day-93\scraper"

# Cria o ambiente virtual e o ativa
python -m venv venv
.\venv\Scripts\Activate.ps1

# Instala as dependências
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Quando o ambiente estiver ativo, o prompt começa com `(venv)`.

### Bloco 2: rodar os testes

```powershell
cd "C:\dev\codigo\udemy\day-93\scraper"
.\venv\Scripts\Activate.ps1
python -m pytest -v
```

Os testes não acessam a internet. Todos devem aparecer como `PASSED`.

### Bloco 3: raspar pelo terminal

```powershell
cd "C:\dev\codigo\udemy\day-93\scraper"
.\venv\Scripts\Activate.ps1
python scrape.py --max-livros 100
```

Para o catálogo completo, use `python scrape.py`, sem o parâmetro. O CSV é salvo em `instance\exports\`.

### Bloco 4: abrir o site

```powershell
cd "C:\dev\codigo\udemy\day-93\scraper"
.\venv\Scripts\Activate.ps1
python run.py
```

Abra **http://127.0.0.1:5000** no navegador. Para parar o servidor, pressione `Ctrl + C` no PowerShell.

Para sair do ambiente virtual, digite `deactivate`.

## 4. Como usar o site

- **Início**: escolha quantos livros coletar e clique em **Raspar catálogo**. Ao terminar, o painel é atualizado.
- **Catálogo**: busque pelo título, filtre por categoria e ordene por preço ou avaliação.
- **Exportações**: baixe qualquer CSV gerado.
- **API**: mostra o status do serviço em JSON.

## 5. Como o scraper funciona

1. Lê o menu lateral do site e obtém a lista de categorias.
2. Para cada categoria, percorre todas as páginas seguindo o link "próxima página".
3. Em cada página, extrai título, preço, avaliação, disponibilidade, capa e link do produto.
4. Pausa 0,2 segundo entre as requisições (configurado em `config.py`), para não sobrecarregar o servidor.
5. Grava tudo em `instance\exports\livros_AAAAMMDD_HHMMSS.csv`.

A lógica de leitura do HTML fica em `app/scraper.py`, nas funções `parse_*`. Elas não fazem requisições, por isso são testadas com HTML de exemplo.

## 6. Colunas do CSV

| Coluna | Descrição | Exemplo |
|---|---|---|
| `titulo` | Título do livro | `A Light in the Attic` |
| `categoria` | Categoria do menu do site | `Poetry` |
| `preco_libras` | Preço em libras, com ponto decimal | `51.77` |
| `avaliacao_estrelas` | Nota de 1 a 5 | `3` |
| `disponibilidade` | Situação do estoque | `Em estoque` |
| `url_capa` | Endereço da imagem da capa | `https://books.toscrape.com/...jpg` |
| `url_produto` | Página do livro no site | `https://books.toscrape.com/...` |
| `coletado_em` | Data e hora da coleta | `2026-12-28 21:05:12` |

**Abrindo no Excel:** use **Dados > De Texto/CSV**, escolha a origem **UTF-8** e o delimitador **vírgula**. Assim os acentos e as colunas aparecem corretamente.

## 7. API

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/status` | Status do serviço |
| GET | `/api/livros` | Lista livros. Parâmetros: `busca`, `categoria`, `ordenar` (`titulo`, `preco_asc`, `preco_desc`, `avaliacao_desc`), `pagina`, `por_pagina` (1 a 100) |
| GET | `/api/estatisticas` | Indicadores do CSV mais recente |
| GET | `/api/exportacoes` | Lista os CSVs gerados |
| GET | `/api/exportacoes/<nome>` | Baixa um CSV |
| POST | `/api/raspar` | Executa a raspagem. Corpo JSON: `{"max_livros": 100}` (1 a 1000) |

Exemplo, no PowerShell, com o servidor rodando em outra janela:

```powershell
Invoke-RestMethod "http://127.0.0.1:5000/api/livros?ordenar=avaliacao_desc&por_pagina=5"
```

## 8. Solução de problemas

**"python não é reconhecido como comando"**
Reinstale o Python marcando *Add python.exe to PATH*, ou use `py` no lugar de `python` em todos os comandos (por exemplo, `py -m venv venv`).

**"A execução de scripts foi desabilitada neste sistema"**
Execute `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force` e tente ativar o ambiente de novo.

**"ModuleNotFoundError: No module named 'flask'"** (ou outro nome de pacote)
O ambiente virtual não está ativo. Confira se o prompt começa com `(venv)`, ative com `.\venv\Scripts\Activate.ps1` e rode o pip de novo.

**"Address already in use" ou porta 5000 ocupada**
Outro programa usa a porta. Encerre o servidor anterior (`Ctrl + C`) ou troque a porta no final de `run.py`.

**"Não foi possível acessar https://books.toscrape.com/"**
Verifique a conexão com a internet e se o firewall ou antivírus não bloqueia o Python.

**Quer recomeçar o ambiente do zero**
Feche o PowerShell, abra-o de novo, entre na pasta do projeto e rode `Remove-Item -Recurse -Force venv`. Depois, execute o Bloco 1.

## 9. Adaptar para outro site

1. Abra o site que deseja raspar e use o Inspecionar (F12) para descobrir as classes CSS dos elementos.
2. Ajuste os seletores em `parse_categories()` e `parse_books_from_page()`, em `app/scraper.py`.
3. Ajuste o campo `CSV_FIELDS` e a classe `Book` se os dados forem outros.
4. Crie testes com um trecho do HTML do novo site, como em `tests/test_scraper.py`.

Antes de raspar qualquer site, leia os termos de uso dele e respeite limites de requisições.
