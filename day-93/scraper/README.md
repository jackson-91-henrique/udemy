# Scraper

Projeto de web scraping com Python e Flask. Ele coleta dados do catálogo de livros
do site [books.toscrape.com](https://books.toscrape.com/), organiza as informações,
mostra um painel e exporta tudo em CSV.

## Recursos

- Raspagem de todas as categorias e páginas (cerca de 1000 livros)
- Painel com indicadores, gráficos e melhores avaliados
- Catálogo com busca, filtro por categoria, ordenação e paginação
- Exportação e download dos arquivos CSV
- API REST em `/api`
- Tema claro e escuro, layout responsivo
- Testes automatizados com pytest

## Início rápido (Windows PowerShell)

O passo a passo completo, com solução de problemas, está em [`docs/guia.md`](docs/guia.md).

```powershell
cd "C:\dev\codigo\udemy\day-93\scraper"
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
```

Depois, abra http://127.0.0.1:5000 no navegador.
