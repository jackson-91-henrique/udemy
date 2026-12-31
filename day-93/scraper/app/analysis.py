"""Filtros, ordenação e estatísticas sobre os livros coletados."""
from __future__ import annotations

from collections import Counter

# (valor usado na URL, texto mostrado ao usuário)
OPCOES_ORDENACAO = [
    ("titulo", "Título (A a Z)"),
    ("preco_asc", "Menor preço"),
    ("preco_desc", "Maior preço"),
    ("avaliacao_desc", "Melhor avaliação"),
]

# chave de ordenação -> (função que extrai o valor, ordem decrescente?)
_ORDENACOES = {
    "titulo": (lambda livro: livro["titulo"].lower(), False),
    "preco_asc": (lambda livro: livro["preco_libras"], False),
    "preco_desc": (lambda livro: livro["preco_libras"], True),
    "avaliacao_desc": (lambda livro: livro["avaliacao_estrelas"], True),
}


def filter_books(livros: list[dict], categoria=None, busca=None, ordenar="titulo") -> list[dict]:
    """Filtra por categoria e pelo texto do título, depois ordena."""
    resultado = list(livros)
    if categoria:
        alvo = categoria.lower()
        resultado = [livro for livro in resultado if livro["categoria"].lower() == alvo]
    if busca:
        termo = busca.lower()
        resultado = [livro for livro in resultado if termo in livro["titulo"].lower()]
    chave, decrescente = _ORDENACOES.get(ordenar, _ORDENACOES["titulo"])
    return sorted(resultado, key=chave, reverse=decrescente)


def build_stats(livros: list[dict]) -> dict:
    """Calcula os números exibidos no painel."""
    total = len(livros)
    contagem_notas = Counter(livro["avaliacao_estrelas"] for livro in livros)
    categorias = Counter(livro["categoria"] for livro in livros)
    preco_medio = sum(livro["preco_libras"] for livro in livros) / total if total else 0.0
    avaliacao_media = sum(livro["avaliacao_estrelas"] for livro in livros) / total if total else 0.0
    return {
        "total_livros": total,
        "preco_medio": round(preco_medio, 2),
        "avaliacao_media": round(avaliacao_media, 2),
        "total_categorias": len(categorias),
        "top_categorias": categorias.most_common(5),
        "distribuicao_avaliacao": {nota: contagem_notas.get(nota, 0) for nota in range(1, 6)},
    }
