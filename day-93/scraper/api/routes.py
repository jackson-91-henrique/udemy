"""Endpoints JSON da aplicação, todos sob o prefixo /api."""
from __future__ import annotations

from flask import Blueprint, abort, jsonify, request, send_from_directory, url_for

from app.analysis import build_stats, filter_books
from app.exporter import describe_exports, load_latest_books, pasta_exportacoes, save_books_csv
from app.scraper import BookScraper, ScraperError
from app.utils import to_int
from config import MAX_LIVROS_RASPAGEM

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.get("/status")
def status():
    return jsonify(status="ok", servico="scraper", versao="1.0.0")


@api_bp.get("/livros")
def listar_livros():
    """Lista livros do CSV mais recente. Aceita: categoria, busca, ordenar, pagina, por_pagina."""
    arquivo, livros = load_latest_books()
    if arquivo is None:
        return jsonify(
            total=0,
            pagina=1,
            por_pagina=0,
            arquivo=None,
            itens=[],
            mensagem="Nenhum CSV encontrado. Execute a raspagem primeiro.",
        )

    categoria = request.args.get("categoria", "").strip() or None
    busca = request.args.get("busca", "").strip() or None
    ordenar = request.args.get("ordenar", "titulo")
    filtrados = filter_books(livros, categoria, busca, ordenar)

    pagina = to_int(request.args.get("pagina"), 1, minimo=1)
    por_pagina = to_int(request.args.get("por_pagina"), 20, minimo=1, maximo=100)
    inicio = (pagina - 1) * por_pagina
    return jsonify(
        total=len(filtrados),
        pagina=pagina,
        por_pagina=por_pagina,
        arquivo=arquivo.name,
        itens=filtrados[inicio : inicio + por_pagina],
    )


@api_bp.get("/estatisticas")
def estatisticas():
    arquivo, livros = load_latest_books()
    return jsonify(arquivo=arquivo.name if arquivo else None, **build_stats(livros))


@api_bp.get("/exportacoes")
def listar_exportacoes():
    itens = describe_exports()
    for item in itens:
        item["download"] = url_for("api.baixar_exportacao", nome=item["nome"])
    return jsonify(total=len(itens), itens=itens)


@api_bp.get("/exportacoes/<nome>")
def baixar_exportacao(nome: str):
    # Aceita apenas os CSVs gerados pelo projeto.
    if not (nome.startswith("livros_") and nome.endswith(".csv")):
        abort(404)
    return send_from_directory(str(pasta_exportacoes()), nome, as_attachment=True)


@api_bp.post("/raspar")
def raspar():
    """Executa a raspagem e grava um novo CSV. Corpo JSON: {"max_livros": 100}."""
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        dados = {}

    try:
        limite = int(dados.get("max_livros", 100))
    except (TypeError, ValueError):
        return jsonify(erro="O campo 'max_livros' deve ser um número inteiro."), 400
    if not 1 <= limite <= MAX_LIVROS_RASPAGEM:
        return jsonify(erro=f"O campo 'max_livros' deve estar entre 1 e {MAX_LIVROS_RASPAGEM}."), 400

    try:
        livros = BookScraper().scrape_catalog(max_books=limite)
    except ScraperError as erro:
        return jsonify(erro=str(erro)), 502

    if not livros:
        return jsonify(erro="Nenhum livro foi coletado. Verifique sua conexão com a internet."), 502

    caminho = save_books_csv(livros)
    return (
        jsonify(
            mensagem="Raspagem concluída com sucesso.",
            total=len(livros),
            arquivo=caminho.name,
            download=url_for("api.baixar_exportacao", nome=caminho.name),
        ),
        201,
    )
