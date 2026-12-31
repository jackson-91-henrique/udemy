# Alimentação e dicas

Site em Flask que mostra informações nutricionais de alimentos. Os alimentos in natura (frutas, legumes, grãos, ovos) vêm da base **USDA FoodData Central**, e os produtos industrializados vêm do **Open Food Facts**, filtrados pelo Brasil. O visitante pode pesquisar um alimento, ver a tabela por 100 g, baixar um PDF ou receber tudo por e-mail.

## Começo rápido (Windows + PowerShell)

Os comandos completos, na ordem, estão em [docs/guia_instalacao.md](docs/guia_instalacao.md), na seção 2. Use sempre a pasta `alimentaçao_E_dicas` criada pelo zip.

Resumo (depois de extrair o zip em `day-96`):

```powershell
cd "C:\dev\codigo\udemy\day-96\alimentaçao_E_dicas"
Test-Path .\requirements-dev.txt
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
python -m pytest
python run.py
```

Acesse: http://127.0.0.1:5000

Para o envio de e-mail e a chave gratuita do USDA, veja a seção 4 do guia.

No PyCharm, escolha como interpretador `venv\Scripts\python.exe` dentro desta pasta (veja a seção 3 do guia).

## Páginas

- `/` — início, com busca e dicas.
- `/buscar?q=...` — alimentos in natura primeiro (USDA), depois produtos industrializados (Open Food Facts, Brasil, mais populares). Nomes fora da lista fazem busca livre na USDA.
- `/frutas` — lista de frutas, legumes e outros alimentos in natura, com fotos e campo de busca.
- `/natural/<número FDC>` e `/alimento/<código de barras>` — tabela nutricional com porção editável, classificação para quem tem diabetes, PDF e envio por e-mail.
- `/foto/<alimento>` — foto própria (em `static/fotos`), foto livre da Wikimedia Commons ou ilustração de reserva.

## Tecnologias

- Python 3, Flask 3 (páginas, rotas e Jinja2)
- requests (chamadas HTTP às APIs)
- ReportLab (geração do PDF)
- smtplib da biblioteca padrão (envio de e-mail)
- pytest (testes, sem acesso à internet)
- HTML, CSS e JavaScript puros no front-end
