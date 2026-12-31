"""Páginas HTML do site (renderizadas com Jinja2)."""
from __future__ import annotations

from math import ceil

from flask import Blueprint, redirect, render_template, request, url_for

from app.analysis import OPCOES_ORDENACAO, build_stats, filter_books
from app.exporter import describe_exports, load_latest_books
from app.utils import to_int

web_bp = Blueprint("web", __name__)

LIVROS_POR_PAGINA = 24


def _paginar(itens: list, pagina: int, por_pagina: int) -> tuple[list, dict]:
    """Recorta a lista da página pedida e devolve as informações de paginação."""
    total_paginas = max(1, ceil(len(itens) / por_pagina))
    pagina = min(max(pagina, 1), total_paginas)
    inicio = (pagina - 1) * por_pagina
    info = {
        "pagina": pagina,
        "total_paginas": total_paginas,
        "tem_anterior": pagina > 1,
        "tem_proximo": pagina < total_paginas,
    }
    return itens[inicio : inicio + por_pagina], info


@web_bp.get("/")
def inicio():
    arquivo, todos = load_latest_books()
    melhores = sorted(
        todos,
        key=lambda livro: (-livro["avaliacao_estrelas"], livro["preco_libras"]),
    )[:6]
    return render_template(
        "index.html",
        arquivo=arquivo,
        stats=build_stats(todos),
        destaques=melhores,
    )


@web_bp.get("/livros")
def livros():
    arquivo, todos = load_latest_books()
    filtros = {
        "busca": request.args.get("busca", "").strip(),
        "categoria": request.args.get("categoria", "").strip(),
        "ordenar": request.args.get("ordenar", "titulo"),
    }
    filtrados = filter_books(
        todos,
        filtros["categoria"] or None,
        filtros["busca"] or None,
        filtros["ordenar"],
    )
    pagina_itens, paginacao = _paginar(
        filtrados,
        to_int(request.args.get("pagina"), 1, minimo=1),
        LIVROS_POR_PAGINA,
    )
    categorias = sorted({livro["categoria"] for livro in todos})
    return render_template(
        "livros.html",
        arquivo=arquivo,
        total=len(todos),
        total_filtrados=len(filtrados),
        livros=pagina_itens,
        paginacao=paginacao,
        filtros=filtros,
        categorias=categorias,
        opcoes_ordenacao=OPCOES_ORDENACAO,
    )


@web_bp.get("/exportacoes")
def exportacoes():
    return render_template("exportacoes.html", arquivos=describe_exports())


@web_bp.get("/favicon.ico")
def favicon():
    # Navegadores pedem /favicon.ico automaticamente: redireciona para o SVG.
    return redirect(url_for("static", filename="favicon/favicon.svg"), code=301)
