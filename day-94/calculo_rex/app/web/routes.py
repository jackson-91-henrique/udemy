"""Páginas HTML do Rex Automatizado."""
from flask import Blueprint, redirect, render_template, url_for

from ..config import Config

bp = Blueprint("web", __name__)


@bp.get("/")
def inicio():
    return render_template("index.html", pagina="inicio")


@bp.get("/jogar")
def jogar():
    return render_template("jogar.html", pagina="jogar", jogo_url=Config.JOGO_URL)


@bp.get("/calibracao")
def calibracao_antiga():
    # Links da antiga tela de calibração agora caem na seção dentro de Jogar
    return redirect(url_for("web.jogar") + "#calibracao")


@bp.get("/historico")
def historico():
    return render_template("historico.html", pagina="historico")
