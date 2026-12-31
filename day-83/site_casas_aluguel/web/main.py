"""Páginas públicas: início, busca, detalhe da casa e favoritos.

Visitantes (sem login) podem ver tudo. Só quem entrou pode favoritar.
"""
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func, select

from app.extensions import db
from app.models import Casa, Favorito
from app.services import consulta_casas, ler_filtros
from app.utils import url_segura

bp = Blueprint("main", __name__)

# Faixas de preço usadas nos atalhos da busca por valor
FAIXAS_PRECO = [
    ("Até R$ 1.000", None, 1000),
    ("R$ 1.000 a R$ 2.000", 1000, 2000),
    ("R$ 2.000 a R$ 3.500", 2000, 3500),
    ("Acima de R$ 3.500", 3500, None),
]


@bp.route("/")
def index():
    destaques = db.session.scalars(
        select(Casa)
        .where(Casa.status == "disponivel")
        .order_by(Casa.criado_em.desc())
        .limit(6)
    ).all()
    total = db.session.scalar(
        select(func.count(Casa.id)).where(Casa.status == "disponivel")
    )
    return render_template("index.html", destaques=destaques, total=total)


@bp.route("/buscar")
def buscar():
    filtros = ler_filtros(request.args)
    paginacao = db.paginate(
        consulta_casas(filtros),
        page=filtros["pagina"],
        per_page=current_app.config["ITENS_POR_PAGINA"],
        error_out=False,
    )
    # Parâmetros atuais (sem a página) para os links de paginação continuarem com os filtros
    base_args = {k: v for k, v in request.args.items() if k != "pagina" and v}
    return render_template(
        "buscar.html",
        paginacao=paginacao,
        filtros=filtros,
        total=paginacao.total,
        faixas=FAIXAS_PRECO,
        base_args=base_args,
    )


@bp.route("/casas/<int:casa_id>")
def casa_detalhe(casa_id):
    casa = db.get_or_404(Casa, casa_id)

    # Conta visualização, exceto quando o próprio dono abre o anúncio
    if not (current_user.is_authenticated and current_user.id == casa.proprietario_id):
        casa.visualizacoes += 1
        db.session.commit()

    relacionadas = db.session.scalars(
        select(Casa)
        .where(Casa.id != casa.id, Casa.status == "disponivel")
        .order_by(Casa.criado_em.desc())
        .limit(3)
    ).all()
    return render_template("casa_detalhe.html", casa=casa, relacionadas=relacionadas)


@bp.route("/casas/<int:casa_id>/favoritar", methods=["POST"])
@login_required
def alternar_favorito(casa_id):
    casa = db.get_or_404(Casa, casa_id)
    favorito = db.session.scalar(
        select(Favorito).where(Favorito.usuario_id == current_user.id, Favorito.casa_id == casa.id)
    )
    if favorito:
        db.session.delete(favorito)
        flash("Casa removida dos favoritos.", "info")
    else:
        db.session.add(Favorito(usuario_id=current_user.id, casa_id=casa.id))
        flash("Casa salva nos seus favoritos.", "sucesso")
    db.session.commit()
    return redirect(url_segura(request.form.get("next")) or url_for("main.casa_detalhe", casa_id=casa.id))


@bp.route("/favoritos")
@login_required
def favoritos():
    casas = db.session.scalars(
        select(Casa)
        .join(Favorito, Favorito.casa_id == Casa.id)
        .where(Favorito.usuario_id == current_user.id)
        .order_by(Favorito.criado_em.desc())
    ).all()
    return render_template("favoritos.html", casas=casas)


@bp.route("/como-funciona")
def sobre():
    return render_template("sobre.html")
