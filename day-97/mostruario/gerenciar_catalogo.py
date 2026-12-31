"""Cadastra as fotos à venda do site. Use para colocar as fotos reais.

    python gerenciar_catalogo.py listar
    python gerenciar_catalogo.py adicionar --titulo "Vale do Pati" --lugar "Chapada Diamantina" --estado "Bahia" --preco "89,90" --imagem "C:\\fotos\\vale.jpg"

Opcionais: --destaque (aparece na vitrine) e --descricao "texto".
A imagem é copiada para app\\static\\fotos. Formatos: jpg, jpeg, png, webp, svg.
"""
import argparse
import sys

from sqlalchemy import select

from app import create_app
from app.catalogo import adicionar_foto
from app.extensions import db
from app.models import Photo
from app.utils import format_brl


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Cadastra e lista as fotos à venda.")
    sub = parser.add_subparsers(dest="comando", required=True)
    sub.add_parser("listar", help="mostra as fotos cadastradas")

    add = sub.add_parser("adicionar", help="cadastra uma foto")
    add.add_argument("--titulo", required=True)
    add.add_argument("--lugar", required=True, help="nome do lugar, ex.: 'Chapada Diamantina'")
    add.add_argument("--estado", required=True, help="estado ou país do lugar")
    add.add_argument("--preco", required=True, help="ex.: 89,90")
    add.add_argument("--imagem", required=True, help="caminho do arquivo da foto")
    add.add_argument("--descricao", default="")
    add.add_argument("--destaque", action="store_true")
    args = parser.parse_args(argv)

    app = create_app()
    with app.app_context():
        if args.comando == "listar":
            fotos = db.session.scalars(select(Photo).order_by(Photo.id)).all()
            if not fotos:
                print("Nenhuma foto cadastrada ainda. Use o comando 'adicionar'.")
            for foto in fotos:
                destaque = " (destaque)" if foto.featured else ""
                print(f"{foto.id:>3}  {foto.title} | {foto.place.name} | {format_brl(foto.price_cents)} | {foto.image}{destaque}")
            return 0

        try:
            foto = adicionar_foto(
                titulo=args.titulo,
                lugar_nome=args.lugar,
                estado=args.estado,
                preco_texto=args.preco,
                arquivo_origem=args.imagem,
                destaque=args.destaque,
                descricao=args.descricao,
            )
        except (ValueError, FileNotFoundError) as erro:
            print(f"Erro: {erro}")
            return 1
        print(f"Foto cadastrada: {foto.title} ({format_brl(foto.price_cents)})")
        print(f"Endereço no site: /fotos/{foto.slug}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
