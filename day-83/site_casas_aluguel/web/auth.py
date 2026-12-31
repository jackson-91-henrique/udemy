"""Cadastro, login e logout."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import select

from app.extensions import db
from app.forms import CadastroForm, LoginForm
from app.models import Usuario
from app.utils import url_segura

bp = Blueprint("auth", __name__)


@bp.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    if current_user.is_authenticated:
        return redirect(url_for("painel.minhas_casas"))

    form = CadastroForm()
    if form.validate_on_submit():
        usuario = Usuario(nome=form.nome.data.strip(), email=form.email.data.strip().lower())
        usuario.definir_senha(form.senha.data)
        db.session.add(usuario)
        db.session.commit()
        login_user(usuario)
        flash("Conta criada com sucesso! Agora você já pode anunciar sua casa.", "sucesso")
        return redirect(url_for("painel.minhas_casas"))
    return render_template("auth/cadastro.html", form=form)


@bp.route("/entrar", methods=["GET", "POST"])
def entrar():
    if current_user.is_authenticated:
        return redirect(url_for("painel.minhas_casas"))

    form = LoginForm()
    if form.validate_on_submit():
        usuario = db.session.scalar(
            select(Usuario).where(Usuario.email == form.email.data.strip().lower())
        )
        if usuario and usuario.verificar_senha(form.senha.data):
            login_user(usuario, remember=form.lembrar.data)
            flash(f"Que bom ver você de volta, {usuario.primeiro_nome}!", "sucesso")
            destino = url_segura(request.args.get("next")) or url_for("painel.minhas_casas")
            return redirect(destino)
        flash("E-mail ou senha incorretos. Confira e tente novamente.", "erro")
    return render_template("auth/entrar.html", form=form)


@bp.route("/sair", methods=["POST"])
@login_required
def sair():
    logout_user()
    flash("Você saiu da sua conta.", "info")
    return redirect(url_for("main.index"))
