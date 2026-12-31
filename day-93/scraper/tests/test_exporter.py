"""Testes de gravação e leitura dos arquivos CSV."""
from app.exporter import latest_export, list_exports, load_books, save_books_csv
from app.scraper import Book


def _livro(titulo="Livro de teste"):
    return Book(
        titulo=titulo,
        categoria="Travel",
        preco_libras=51.77,
        avaliacao_estrelas=3,
        disponibilidade="Em estoque",
        url_capa="https://exemplo.com/capa.jpg",
        url_produto="https://exemplo.com/livro",
    )


def test_salva_e_le_o_csv_preservando_acentos(tmp_path):
    caminho = save_books_csv([_livro("Acentuação: ção")], directory=tmp_path)
    assert caminho.suffix == ".csv"
    assert caminho.name.startswith("livros_")

    linhas = load_books(caminho)
    assert len(linhas) == 1
    assert linhas[0]["titulo"] == "Acentuação: ção"
    assert linhas[0]["preco_libras"] == 51.77
    assert linhas[0]["avaliacao_estrelas"] == 3


def test_latest_export_encontra_o_arquivo_mais_recente(tmp_path):
    assert latest_export(tmp_path) is None
    caminho = save_books_csv([_livro()], directory=tmp_path)
    assert latest_export(tmp_path) == caminho
    assert list_exports(tmp_path) == [caminho]
