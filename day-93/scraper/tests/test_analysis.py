"""Testes de filtros, ordenação, estatísticas e formatação."""
from app.analysis import build_stats, filter_books
from app.utils import formatar_decimal, to_int

LIVROS = [
    {"titulo": "B Book", "categoria": "Travel", "preco_libras": 20.0, "avaliacao_estrelas": 5},
    {"titulo": "A Book", "categoria": "Poetry", "preco_libras": 10.0, "avaliacao_estrelas": 3},
    {"titulo": "C Book", "categoria": "Travel", "preco_libras": 30.0, "avaliacao_estrelas": 1},
]


def test_filter_books_por_categoria_ignora_maiusculas():
    resultado = filter_books(LIVROS, categoria="travel")
    assert [livro["titulo"] for livro in resultado] == ["B Book", "C Book"]


def test_filter_books_por_busca_no_titulo():
    resultado = filter_books(LIVROS, busca="a book")
    assert [livro["titulo"] for livro in resultado] == ["A Book"]


def test_filter_books_ordenacoes():
    titulos = lambda lista: [livro["titulo"] for livro in lista]  # noqa: E731
    assert titulos(filter_books(LIVROS, ordenar="titulo")) == ["A Book", "B Book", "C Book"]
    assert titulos(filter_books(LIVROS, ordenar="preco_asc")) == ["A Book", "B Book", "C Book"]
    assert titulos(filter_books(LIVROS, ordenar="preco_desc")) == ["C Book", "B Book", "A Book"]
    assert filter_books(LIVROS, ordenar="avaliacao_desc")[0]["titulo"] == "B Book"


def test_filter_books_com_ordenacao_invalida_usa_titulo():
    assert filter_books(LIVROS, ordenar="qualquer-coisa")[0]["titulo"] == "A Book"


def test_build_stats_calcula_os_indicadores():
    stats = build_stats(LIVROS)
    assert stats["total_livros"] == 3
    assert stats["preco_medio"] == 20.0
    assert stats["avaliacao_media"] == 3.0
    assert stats["total_categorias"] == 2
    assert stats["top_categorias"][0] == ("Travel", 2)
    assert stats["distribuicao_avaliacao"] == {1: 1, 2: 0, 3: 1, 4: 0, 5: 1}


def test_build_stats_sem_livros_nao_quebra():
    stats = build_stats([])
    assert stats["total_livros"] == 0
    assert stats["preco_medio"] == 0.0
    assert stats["top_categorias"] == []


def test_formatar_decimal_usa_virgula():
    assert formatar_decimal(51.77) == "51,77"
    assert formatar_decimal(3, 1) == "3,0"


def test_to_int_aplica_padrao_e_limites():
    assert to_int(None, 5) == 5
    assert to_int("abc", 5) == 5
    assert to_int("0", 1, minimo=1) == 1
    assert to_int("500", 20, minimo=1, maximo=100) == 100
