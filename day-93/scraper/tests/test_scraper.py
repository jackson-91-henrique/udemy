"""Testes do motor de scraping. Não acessam a internet: usam HTML de exemplo."""
import pytest
import requests
from bs4 import BeautifulSoup

from app.scraper import (
    BookScraper,
    ScraperError,
    find_next_page,
    parse_books_from_page,
    parse_categories,
    parse_price,
    parse_rating,
)

BASE = "https://books.toscrape.com/"
URL_PAGINA = "https://books.toscrape.com/catalogue/page-1.html"
URL_CATEGORIA = "https://books.toscrape.com/catalogue/category/books/travel_2/index.html"
URL_CATEGORIA_P2 = "https://books.toscrape.com/catalogue/category/books/travel_2/page-2.html"


def cartao(titulo, href, preco="£10.00", nota="Three", disponibilidade="In stock"):
    """Monta um cartão de livro com a mesma estrutura HTML do site."""
    return f"""
    <article class="product_pod">
      <div class="image_container">
        <a href="{href}"><img src="../media/cache/capa.jpg" alt="{titulo}"></a>
      </div>
      <p class="star-rating {nota}"><i class="icon-star"></i></p>
      <h3><a href="{href}" title="{titulo}">{titulo[:18]}...</a></h3>
      <div class="product_price">
        <p class="price_color">{preco}</p>
        <p class="instock availability">
          <i class="icon-ok"></i>
          {disponibilidade}
        </p>
      </div>
    </article>
    """


PAGINA_HTML = f"""
<html><body>
  <ol class="row">
    <li>{cartao("A Light in the Attic", "a-light-in-the-attic_1000/index.html", preco="£51.77", nota="Three")}</li>
    <li>{cartao("Tipping the Velvet", "tipping-the-velvet_999/index.html", preco="Â£10.00", nota="Five", disponibilidade="Out of stock")}</li>
  </ol>
  <ul class="pager"><li class="next"><a href="page-2.html">next</a></li></ul>
</body></html>
"""


def test_parse_price_ignora_o_simbolo_da_moeda():
    assert parse_price("£51.77") == 51.77
    assert parse_price("Â£10.00") == 10.0


def test_parse_price_rejeita_texto_sem_numero():
    with pytest.raises(ValueError):
        parse_price("sem preço")


def test_parse_rating_converte_a_palavra_em_numero():
    com_nota = BeautifulSoup('<p class="star-rating Four"></p>', "html.parser").p
    sem_nota = BeautifulSoup('<p class="star-rating"></p>', "html.parser").p
    assert parse_rating(com_nota) == 4
    assert parse_rating(sem_nota) == 0


def test_parse_books_extrai_os_campos_do_primeiro_livro():
    livros = parse_books_from_page(PAGINA_HTML, URL_PAGINA, "Poetry")
    assert len(livros) == 2
    primeiro = livros[0]
    assert primeiro.titulo == "A Light in the Attic"
    assert primeiro.categoria == "Poetry"
    assert primeiro.preco_libras == 51.77
    assert primeiro.avaliacao_estrelas == 3
    assert primeiro.disponibilidade == "Em estoque"
    assert primeiro.url_produto == "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
    assert primeiro.url_capa == "https://books.toscrape.com/media/cache/capa.jpg"


def test_parse_books_traduz_a_disponibilidade_do_segundo_livro():
    segundo = parse_books_from_page(PAGINA_HTML, URL_PAGINA, "Poetry")[1]
    assert segundo.preco_libras == 10.0
    assert segundo.avaliacao_estrelas == 5
    assert segundo.disponibilidade == "Esgotado"


def test_parse_categories_lista_as_categorias_sem_o_link_geral():
    html = """
    <div class="side_categories"><ul class="nav nav-list">
      <li><a href="catalogue/category/books_1/index.html">Books</a>
        <ul>
          <li><a href="catalogue/category/books/travel_2/index.html">
              Travel
          </a></li>
        </ul>
      </li>
    </ul></div>
    """
    assert parse_categories(html, BASE) == [("Travel", URL_CATEGORIA)]


def test_find_next_page_devolve_o_proximo_link_ou_none():
    html = '<ul class="pager"><li class="next"><a href="page-2.html">next</a></li></ul>'
    assert find_next_page(html, URL_PAGINA) == "https://books.toscrape.com/catalogue/page-2.html"
    assert find_next_page("<p>Última página</p>", URL_PAGINA) is None


class RespostaFalsa:
    def __init__(self, conteudo: bytes):
        self.content = conteudo

    def raise_for_status(self):
        return None


class SessaoFalsa:
    """Imita requests.Session, devolvendo HTML de exemplo sem acessar a internet."""

    def __init__(self, paginas: dict):
        self.paginas = paginas
        self.chamadas: list[str] = []

    def get(self, url, timeout=None):
        self.chamadas.append(url)
        if url not in self.paginas:
            raise requests.ConnectionError(f"sem resposta simulada para {url}")
        return RespostaFalsa(self.paginas[url].encode("utf-8"))


def _paginas_de_exemplo() -> dict:
    navegacao = (
        '<div class="side_categories"><ul class="nav nav-list"><li>'
        '<a href="catalogue/category/books_1/index.html">Books</a><ul>'
        '<li><a href="catalogue/category/books/travel_2/index.html">Travel</a></li>'
        "</ul></li></ul></div>"
    )
    pagina_1 = (
        "<html><body>"
        + cartao("Livro 1", "livro-1/index.html")
        + "<ul class='pager'><li class='next'><a href='page-2.html'>next</a></li></ul>"
        + "</body></html>"
    )
    pagina_2 = "<html><body>" + cartao("Livro 2", "livro-2/index.html") + "</body></html>"
    return {
        BASE: f"<html><body>{navegacao}</body></html>",
        URL_CATEGORIA: pagina_1,
        URL_CATEGORIA_P2: pagina_2,
    }


def test_scrape_catalog_percorre_categorias_e_paginas():
    sessao = SessaoFalsa(_paginas_de_exemplo())
    livros = BookScraper(session=sessao, delay=0).scrape_catalog()
    assert [livro.titulo for livro in livros] == ["Livro 1", "Livro 2"]
    assert {livro.categoria for livro in livros} == {"Travel"}
    assert sessao.chamadas == [BASE, URL_CATEGORIA, URL_CATEGORIA_P2]


def test_scrape_catalog_respeita_o_limite_de_livros():
    sessao = SessaoFalsa(_paginas_de_exemplo())
    livros = BookScraper(session=sessao, delay=0).scrape_catalog(max_books=1)
    assert len(livros) == 1


def test_falha_de_rede_vira_scraper_error():
    with pytest.raises(ScraperError):
        BookScraper(session=SessaoFalsa({}), delay=0).scrape_catalog()
