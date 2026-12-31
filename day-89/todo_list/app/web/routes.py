"""Rotas das páginas HTML."""
from flask import flash, redirect, render_template, url_for
from flask_login import current_user, login_user, logout_user

from app.extensions import db
from app.listas_prontas import MODELOS_PRONTOS
from app.models import Usuario
from app.servicos import listas_do_usuario, listas_publicas
from app.web import web_bp
from app.web.forms import CadastroForm, EntrarForm


@web_bp.get("/")
def index():
    return render_template("index.html")


@web_bp.get("/lista")
def lista():
    """Página de listas. Funciona sem login.

    - 'listas': as listas da própria pessoa (privadas e públicas), só com login.
    - 'publicas': todas as listas públicas, para Listas prontas (com ou sem login).
    """
    usuario_id = current_user.id if current_user.is_authenticated else None
    minhas = []
    if usuario_id is not None:
        minhas = [item.para_dict(usuario_id) for item in listas_do_usuario(usuario_id)]
    publicas = [item.para_dict(usuario_id) for item in listas_publicas()]
    dados = {
        "autenticado": usuario_id is not None,
        "usuario": current_user.para_dict() if usuario_id is not None else None,
        "listas": minhas,
        "publicas": publicas,
        "modelos": MODELOS_PRONTOS,
    }
    return render_template("lista.html", dados=dados)


@web_bp.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    if current_user.is_authenticated:
        return redirect(url_for("web.lista"))

    formulario = CadastroForm()
    if formulario.validate_on_submit():
        usuario = Usuario(
            nome=(formulario.nome.data or "").strip(),
            email=(formulario.email.data or "").strip().lower(),
        )
        usuario.definir_senha(formulario.senha.data or "")
        db.session.add(usuario)
        db.session.commit()
        login_user(usuario)
        flash("Conta criada! Suas listas agora podem ficar salvas na sua conta.", "success")
        return redirect(url_for("web.lista"))

    return render_template("auth/cadastro.html", form=formulario)


@web_bp.route("/entrar", methods=["GET", "POST"])
def entrar():
    if current_user.is_authenticated:
        return redirect(url_for("web.lista"))

    formulario = EntrarForm()
    if formulario.validate_on_submit():
        email = (formulario.email.data or "").strip().lower()
        usuario = db.session.execute(
            db.select(Usuario).filter_by(email=email)
        ).scalar_one_or_none()
        if usuario and usuario.verificar_senha(formulario.senha.data or ""):
            login_user(usuario, remember=bool(formulario.lembrar.data))
            flash(f"Bem-vindo de volta, {usuario.nome.split()[0]}!", "success")
            return redirect(url_for("web.lista"))
        flash("E-mail ou senha incorretos. Confira os dados e tente novamente.", "error")

    return render_template("auth/entrar.html", form=formulario)


@web_bp.post("/sair")
def sair():
    logout_user()
    flash("Você saiu da sua conta. Listas públicas continuam disponíveis em Listas prontas.", "info")
    return redirect(url_for("web.index"))


@web_bp.get("/favicon.ico")
def favicon():
    return redirect(url_for("static", filename="favicon/favicon.ico"), code=301)
