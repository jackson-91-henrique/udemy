"""Configurações centrais do projeto Scraper."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Pastas do projeto
STATIC_DIR = BASE_DIR / "static"
TEMPLATE_DIR = BASE_DIR / "template"
INSTANCE_DIR = BASE_DIR / "instance"
EXPORT_DIR = INSTANCE_DIR / "exports"

# Site de origem (criado para praticar web scraping)
SITE_BASE_URL = "https://books.toscrape.com/"

# Comportamento do scraper
SCRAPER_USER_AGENT = "ScraperPortfolio/1.0 (projeto de estudo)"
REQUEST_TIMEOUT = 15  # segundos por requisição
REQUEST_DELAY = 0.2  # pausa entre requisições, para não sobrecarregar o servidor
MAX_RETRIES = 3
MAX_LIVROS_RASPAGEM = 1000


class Config:
    """Configurações lidas pelo Flask (app.config)."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "troque-esta-chave-em-producao")
