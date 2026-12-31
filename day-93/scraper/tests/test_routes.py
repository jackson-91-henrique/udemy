"""Testes das rotas da API e das páginas do site."""
import pytest

from app import create_app
from app.exporter import save_books_csv
from app.scraper import Book, ScraperError


def _livro(titulo, categoria="Travel", preco=51.77, estrelas=3):
    slug = titulo.replace(" ", "-").lower()
    return Book(
        titulo=titulo,
        categoria=categoria,
        preco_libras=preco,
        avaliacao_estrelas=estrelas,
        disponibilidade="Em estoque",
        url_capa="https://exemplo.com/capa.jpg",
        url_produto=f"https://exemplo.com/{slug}",
    )


@pytest.fixture
def pasta_exportacoes(tmp_path, monkeypatch):
    # Os testes gravam os CSVs em uma pasta temporária, não em instance/exports.
    monkeypatch.setattr("app.exporter.EXPORT_DIR", tmp_path)
    return tmp_path


@pytest.fixture
def cliente(pasta_exportacoes):
    return create_app({"TESTING": True}).test_client()


@pytest.fixture
def cliente_com_dados(pasta_exportacoes, cliente):
    save_books_csv(
        [
            _livro("A Light in the Attic", preco=51.77, estrelas=3),
            _livro("Sharp Objects", categoria="Mystery", preco=47.82, estrelas=4),
        ],
        directory=pasta_exportacoes,
    )
    return cliente


def test_status_da_api(cliente):
    resposta = cliente.get("/api/status")
    assert resposta.status_code == 200
    assert resposta.get_json()["status"] == "ok"


def test_livros_sem_dados_informa_a_situacao(cliente):
    dados = cliente.get("/api/livros").get_json()
    assert dados["total"] == 0
    assert dados["itens"] == []


def test_livros_com_busca_e_ordenacao(cliente_com_dados):
    dados = cliente_com_dados.get("/api/livros?busca=sharp").get_json()
    assert dados["total"] == 1
    assert dados["itens"][0]["titulo"] == "Sharp Objects"

    ordenados = cliente_com_dados.get("/api/livros?ordenar=preco_asc").get_json()
    assert [item["titulo"] for item in ordenados["itens"]] == ["Sharp Objects", "A Light in the Attic"]


def test_estatisticas(cliente_com_dados):
    dados = cliente_com_dados.get("/api/estatisticas").get_json()
    assert dados["total_livros"] == 2
    assert dados["total_categorias"] == 2


def test_raspar_rejeita_limites_invalidos(cliente):
    assert cliente.post("/api/raspar", json={"max_livros": 0}).status_code == 400
    assert cliente.post("/api/raspar", json={"max_livros": "muitos"}).status_code == 400


def test_exportacoes_listam_e_baixam_o_csv(cliente_com_dados):
    lista = cliente_com_dados.get("/api/exportacoes").get_json()
    assert lista["total"] == 1
    nome = lista["itens"][0]["nome"]

    download = cliente_com_dados.get(f"/api/exportacoes/{nome}")
    assert download.status_code == 200
    assert "attachment" in download.headers["Content-Disposition"]
    download.close()


def test_arquivo_fora_do_padrao_nao_pode_ser_baixado(cliente_com_dados):
    assert cliente_com_dados.get("/api/exportacoes/segredo.txt").status_code == 404


def test_erro_404_da_api_responde_em_json(cliente):
    resposta = cliente.get("/api/nao-existe")
    assert resposta.status_code == 404
    assert resposta.get_json()["erro"]


def test_paginas_do_site_sem_dados(cliente):
    inicio = cliente.get("/").get_data(as_text=True)
    assert "Ainda não há dados" in inicio
    assert cliente.get("/livros").status_code == 200
    assert cliente.get("/exportacoes").status_code == 200
    assert cliente.get("/favicon.ico").status_code == 301


def test_paginas_do_site_com_dados(cliente_com_dados):
    html_inicio = cliente_com_dados.get("/").get_data(as_text=True)
    assert "Sharp Objects" in html_inicio
    assert "Melhores avaliados" in html_inicio

    html_catalogo = cliente_com_dados.get("/livros?categoria=Mystery").get_data(as_text=True)
    assert "Sharp Objects" in html_catalogo
    assert "A Light in the Attic" not in html_catalogo

    html_exportacoes = cliente_com_dados.get("/exportacoes").get_data(as_text=True)
    assert "livros_" in html_exportacoes


def test_raspar_grava_csv_e_responde_201(cliente, pasta_exportacoes, monkeypatch):
    class ScraperSimulado:
        def scrape_catalog(self, max_books=None, on_progress=None):
            return [_livro("Livro Simulado")]

    monkeypatch.setattr("api.routes.BookScraper", ScraperSimulado)
    resposta = cliente.post("/api/raspar", json={"max_livros": 5})
    assert resposta.status_code == 201
    dados = resposta.get_json()
    assert dados["total"] == 1
    assert dados["download"].startswith("/api/exportacoes/livros_")
    assert list(pasta_exportacoes.glob("livros_*.csv"))


def test_raspar_com_falha_de_rede_responde_502(cliente, monkeypatch):
    class ScraperComFalha:
        def scrape_catalog(self, max_books=None, on_progress=None):
            raise ScraperError("sem conexão com a internet")

    monkeypatch.setattr("api.routes.BookScraper", ScraperComFalha)
    resposta = cliente.post("/api/raspar", json={"max_livros": 5})
    assert resposta.status_code == 502
    assert "sem conexão" in resposta.get_json()["erro"]
