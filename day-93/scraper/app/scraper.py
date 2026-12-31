"""Motor de web scraping do catálogo de livros (books.toscrape.com).

- As funções `parse_*` recebem HTML e devolvem dados. Não fazem rede,
  por isso são fáceis de testar.
- A classe `BookScraper` faz as requisições HTTP e percorre categorias e páginas.
"""
from __future__ import annotations

import re
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config import MAX_RETRIES, REQUEST_DELAY, REQUEST_TIMEOUT, SCRAPER_USER_AGENT, SITE_BASE_URL

CSV_FIELDS = [
    "titulo",
    "categoria",
    "preco_libras",
    "avaliacao_estrelas",
    "disponibilidade",
    "url_capa",
    "url_produto",
    "coletado_em",
]

# O site representa a nota com uma palavra na classe CSS: "star-rating Three".
AVALIACOES = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

# Traduz a disponibilidade para o português.
TRADUCOES_DISPONIBILIDADE = {"in stock": "Em estoque", "out of stock": "Esgotado"}


class ScraperError(Exception):
    """Falha de rede, resposta HTTP inválida ou estrutura da página inesperada."""


@dataclass
class Book:
    """Um livro coletado. A ordem dos campos é a ordem das colunas do CSV."""

    titulo: str
    categoria: str
    preco_libras: float
    avaliacao_estrelas: int
    disponibilidade: str
    url_capa: str
    url_produto: str
    coletado_em: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def to_row(self) -> dict:
        return asdict(self)


def normalize_text(texto: str) -> str:
    """Remove quebras de linha e espaços repetidos."""
    return " ".join(texto.split())


def traduzir_disponibilidade(texto: str) -> str:
    return TRADUCOES_DISPONIBILIDADE.get(texto.lower(), texto)


def parse_price(texto: str) -> float:
    """Extrai o número do preço, ignorando o símbolo da moeda (£, Â£ ...)."""
    encontrado = re.search(r"\d+(?:[.,]\d+)?", texto)
    if not encontrado:
        raise ValueError(f"Preço inválido: {texto!r}")
    return float(encontrado.group().replace(",", "."))


def parse_rating(tag) -> int:
    """Converte a classe da avaliação (ex.: 'star-rating Three') em número de estrelas."""
    for classe in tag.get("class", []):
        if classe in AVALIACOES:
            return AVALIACOES[classe]
    return 0


def parse_categories(html, base_url: str = SITE_BASE_URL) -> list[tuple[str, str]]:
    """Lê o menu lateral e devolve pares (nome, url) de cada categoria."""
    soup = BeautifulSoup(html, "html.parser")
    categorias = []
    for link in soup.select("ul.nav-list > li > ul > li > a"):
        href = link.get("href")
        if href:
            categorias.append((normalize_text(link.get_text()), urljoin(base_url, href)))
    return categorias


def parse_books_from_page(html, page_url: str, categoria: str) -> list[Book]:
    """Extrai os livros de uma página de listagem."""
    soup = BeautifulSoup(html, "html.parser")
    livros: list[Book] = []
    for cartao in soup.select("article.product_pod"):
        link = cartao.select_one("h3 a")
        preco = cartao.select_one("p.price_color")
        avaliacao = cartao.select_one("p.star-rating")
        imagem = cartao.select_one("div.image_container img")
        if not (link and preco and avaliacao and imagem):
            continue  # cartão incompleto: ignora em vez de interromper a raspagem
        try:
            valor = parse_price(preco.get_text())
        except ValueError:
            continue
        disponibilidade = cartao.select_one("p.availability")
        texto_disponibilidade = normalize_text(disponibilidade.get_text()) if disponibilidade else ""
        livros.append(
            Book(
                titulo=(link.get("title") or normalize_text(link.get_text())).strip(),
                categoria=categoria,
                preco_libras=valor,
                avaliacao_estrelas=parse_rating(avaliacao),
                disponibilidade=traduzir_disponibilidade(texto_disponibilidade) or "Indisponível",
                url_capa=urljoin(page_url, imagem.get("src", "")),
                url_produto=urljoin(page_url, link.get("href", "")),
            )
        )
    return livros


def find_next_page(html, current_url: str) -> str | None:
    """Devolve a URL da próxima página, ou None se esta for a última."""
    soup = BeautifulSoup(html, "html.parser")
    proximo = soup.select_one("li.next > a")
    if proximo and proximo.get("href"):
        return urljoin(current_url, proximo["href"])
    return None


def build_session() -> requests.Session:
    """Cria uma sessão HTTP com identificação, tempo limite e novas tentativas."""
    session = requests.Session()
    session.headers.update(
        {"User-Agent": SCRAPER_USER_AGENT, "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8"}
    )
    retry = Retry(
        total=MAX_RETRIES,
        backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    adaptador = HTTPAdapter(max_retries=retry)
    session.mount("http://", adaptador)
    session.mount("https://", adaptador)
    return session


class BookScraper:
    """Percorre todas as categorias do site e coleta os livros."""

    def __init__(self, session=None, delay: float = REQUEST_DELAY, timeout: int = REQUEST_TIMEOUT):
        self.session = session or build_session()
        self.delay = delay
        self.timeout = timeout

    def _get(self, url: str) -> bytes:
        try:
            resposta = self.session.get(url, timeout=self.timeout)
            resposta.raise_for_status()
        except requests.RequestException as erro:
            # A causa técnica fica encadeada (from erro) para quem precisar depurar.
            raise ScraperError(
                f"Não foi possível acessar {url}. Verifique sua conexão com a internet e tente novamente."
            ) from erro
        time.sleep(self.delay)  # pausa educada entre requisições
        return resposta.content

    def get_categories(self) -> list[tuple[str, str]]:
        categorias = parse_categories(self._get(SITE_BASE_URL))
        if not categorias:
            raise ScraperError("Nenhuma categoria encontrada. A estrutura do site pode ter mudado.")
        return categorias

    def scrape_catalog(
        self,
        max_books: int | None = None,
        on_progress: Callable[[str, int], None] | None = None,
    ) -> list[Book]:
        """Coleta livros de todas as categorias. Para ao atingir `max_books`, se informado."""
        livros: list[Book] = []
        vistos: set[str] = set()
        for nome, url_categoria in self.get_categories():
            url_pagina = url_categoria
            paginas_visitadas: set[str] = set()
            while url_pagina and url_pagina not in paginas_visitadas:
                paginas_visitadas.add(url_pagina)
                html = self._get(url_pagina)
                for livro in parse_books_from_page(html, url_pagina, nome):
                    if livro.url_produto in vistos:
                        continue
                    vistos.add(livro.url_produto)
                    livros.append(livro)
                    if max_books and len(livros) >= max_books:
                        return livros
                url_pagina = find_next_page(html, url_pagina)
            if on_progress:
                on_progress(nome, len(livros))
        return livros
