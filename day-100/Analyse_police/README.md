# Analyse Police

Site em Flask que responde às perguntas do notebook **Fatal Force** (Dia 100 — Professional Portfolio).
Cruza as mortes causadas por policiais em serviço nos EUA (The Washington Post, de 2015 a 2017) com dados do
Censo americano de 2015 sobre pobreza, escolaridade, renda e composição racial.

Os dados desta versão terminam em julho de 2017. Veja `docs/METODOLOGIA.md`, seção 6, para o que falta
atualizar e como fazer isso.

## Estrutura do projeto

```
Analyse_police/
├── run.py                  # ponto de entrada: python run.py
├── requirements.txt        # versões fixadas das bibliotecas
├── pytest.ini              # configuração dos testes
├── README.md
├── app/                    # pacote da aplicação
│   ├── __init__.py         # create_app(): fábrica do Flask, filtros e erro 404
│   ├── config.py           # configurações (pasta data, chave secreta)
│   ├── api/                # blueprint JSON (prefixo /api)
│   │   └── routes.py       # GRAFICOS: nomes usados pela página e pelo JavaScript
│   ├── web/                # blueprint das páginas HTML
│   │   └── routes.py       # início e análise
│   ├── services/           # regras de negócio (sem Flask)
│   │   ├── dados.py        # leitura e limpeza dos CSVs
│   │   ├── analise.py      # cálculos de cada pergunta do notebook
│   │   └── formato.py      # números e percentuais no padrão brasileiro
│   ├── templates/          # páginas Jinja2 (nome padrão do Flask: templates)
│   └── static/
│       ├── css/style.css
│       ├── js/graficos.js          # desenha os gráficos com Plotly
│       ├── js/vendor/plotly.min.js # Plotly.js 2.35.2 (local, sem CDN)
│       ├── img/logo.svg            # logotipo do cabeçalho
│       └── favicon/favicon.svg     # ícone da aba do navegador
├── data/                   # CSVs originais (windows-1252)
├── docs/
│   ├── METODOLOGIA.md      # fontes, limpeza, cruzamentos, limitações e atualização
│   └── RESPOSTAS.md        # resposta a cada pergunta do notebook
├── instance/               # configuração local opcional (instance/config.py)
├── tests/                  # testes automatizados (pytest)
└── venv/                   # ambiente virtual (criado por você; não vem no zip)
```

## Como rodar (Windows, PowerShell)

Pré-requisito: Python 3.11, 3.12 ou 3.13. O projeto foi testado com as três. Os comandos abaixo partem da
pasta do projeto.

```powershell
cd C:\dev\codigo\udemy\day-100\Analyse_police
python --version
python -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m pytest
python run.py
```

Depois abra **http://127.0.0.1:5000** no navegador. Para parar o servidor, pressione `Ctrl + C`.

As versões de numpy (2.3.4) e pandas (2.3.3) fixadas no `requirements.txt` têm pacotes prontos para Windows,
então o pip não precisa compilar nada. Não é preciso instalar Visual C++ nem outro compilador.

Nas próximas vezes basta:

```powershell
cd C:\dev\codigo\udemy\day-100\Analyse_police
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python run.py
```

O prompt mostra `(venv)` quando o ambiente está ativo. Para sair dele, use `deactivate`.

### Problemas comuns

| Sintoma | Causa e solução |
| --- | --- |
| `Activate.ps1 não pode ser carregado porque a execução de scripts está desabilitada` | Rode `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` na mesma janela e ative a venv de novo. |
| `Preparing metadata (pyproject.toml) did not run successfully` ao instalar o numpy | Versão antiga do `requirements.txt`. Confira que aparece `numpy==2.3.4`, rode `python -m pip install --upgrade pip` e depois `pip install -r requirements.txt`. Se ainda falhar, apague a pasta `venv`, crie de novo e use Python 3.12 ou 3.13. |
| `ModuleNotFoundError: No module named 'flask'` | A venv não está ativa. Confira se o prompt mostra `(venv)` e rode `pip install -r requirements.txt`. |
| `Arquivo de dados não encontrado` | Os cinco CSVs precisam estar dentro da pasta `data\`. |
| `Address already in use` | A porta 5000 está ocupada. Feche o outro servidor ou troque a porta em `run.py`. |
| Gráficos com mensagem de erro | Abra o console do navegador (F12) e confira a mensagem. |

## Rotas

| Endereço | O que mostra |
| --- | --- |
| `/` | Início, com números principais e destaques |
| `/analise` | As 16 análises do notebook, com gráficos e respostas |

API JSON (prefixo `/api`):

| Rota | Retorno |
| --- | --- |
| `/api/resumo` | Números principais e destaques |
| `/api/graficos/<nome>` | Dados de um gráfico (ex.: `pobreza-estados`, `armas`, `mapa-estados`) |

Os nomes de gráficos estão em `GRAFICOS` (`app/api/routes.py`). O mesmo nome aparece em
`data-grafico` no template `analise.html` e como chave em `RENDERIZADORES` (`graficos.js`).
Os testes verificam que os três lados batem.

## Testes

```powershell
python -m pytest -v
```

São 45 testes: limpeza dos dados, números das análises, todas as rotas da API, páginas, endereços de
gráficos e consistência dos nomes entre API, HTML e JavaScript.

## Observações

- O site não tem login nem formulários. Os CSVs da pasta `data\` são lidos uma vez por processo e ficam em memória.
- Para mudar a chave secreta, defina a variável de ambiente `SECRET_KEY` antes de rodar `python run.py`.
- Metodologia e limitações: `docs/METODOLOGIA.md`. Respostas às perguntas: `docs/RESPOSTAS.md`.
