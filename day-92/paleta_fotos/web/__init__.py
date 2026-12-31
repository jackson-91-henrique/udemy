import sqlite3

from flask import Blueprint, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import get_db
from app.services import listar_cores, listar_paletas

bp = Blueprint("web", __name__)


@bp.get("/")
def index():
    db = get_db()
    todas = listar_paletas(db)
    prontas = [p for p in todas if p["origem"] == "pronta"]
    salvas = sorted((p for p in todas if p["origem"] != "pronta"), key=lambda p: p["id"], reverse=True)
    return render_template(
        "index.html",
        paletas_prontas=prontas,
        paletas_salvas=salvas,
        cores_salvas=listar_cores(db),
    )


@bp.route("/registro", methods=["GET", "POST"])
def registro():
    erro = None
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        if not nome or not email or len(senha) < 6:
            erro = "Preencha tudo. A senha precisa ter pelo menos 6 caracteres."
        else:
            db = get_db()
            try:
                cursor = db.execute(
                    "INSERT INTO usuarios (nome, email, senha_hash) VALUES (?, ?, ?)",
                    (nome, email, generate_password_hash(senha)),
                )
                db.commit()
            except sqlite3.IntegrityError:
                erro = "Esse e-mail já está cadastrado."
            else:
                session.clear()
                session["usuario_id"] = cursor.lastrowid
                return redirect(url_for("web.index"))
    return render_template("registro.html", erro=erro)


@bp.route("/entrar", methods=["GET", "POST"])
def entrar():
    erro = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        usuario = get_db().execute(
            "SELECT id, senha_hash FROM usuarios WHERE email = ?", (email,)
        ).fetchone()
        if usuario and check_password_hash(usuario["senha_hash"], senha):
            session.clear()
            session["usuario_id"] = usuario["id"]
            return redirect(url_for("web.index"))
        erro = "E-mail ou senha incorretos."
    return render_template("entrar.html", erro=erro)


@bp.get("/sair")
def sair():
    session.clear()
    return redirect(url_for("web.index"))
