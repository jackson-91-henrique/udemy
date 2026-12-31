"""Executa a raspagem pelo terminal e gera o CSV em instance/exports/.

Exemplos:
    python scrape.py                  -> raspa o catálogo completo
    python scrape.py --max-livros 100 -> raspa apenas 100 livros
"""
import argparse
import sys

from app.exporter import save_books_csv
from app.scraper import BookScraper, ScraperError


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Raspa o catálogo de livros e gera um CSV.")
    parser.add_argument(
        "--max-livros",
        type=int,
        default=None,
        help="Limite de livros a coletar (padrão: catálogo completo, cerca de 1000).",
    )
    args = parser.parse_args(argv)
    if args.max_livros is not None and args.max_livros < 1:
        parser.error("--max-livros deve ser maior que zero.")

    def mostrar_progresso(categoria: str, total: int) -> None:
        print(f"  categoria {categoria}: {total} livros coletados até agora")

    print("Iniciando a raspagem de books.toscrape.com ...")
    try:
        livros = BookScraper().scrape_catalog(max_books=args.max_livros, on_progress=mostrar_progresso)
    except ScraperError as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    if not livros:
        print("Nenhum livro foi coletado. Verifique a conexão com a internet.", file=sys.stderr)
        return 1

    caminho = save_books_csv(livros)
    print(f"Concluído: {len(livros)} livros salvos em {caminho}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
