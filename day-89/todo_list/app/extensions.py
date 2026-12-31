"""Extensões do Flask, criadas aqui e iniciadas na fábrica da aplicação."""
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base das tabelas no estilo SQLAlchemy 2.0: cada coluna tem tipo declarado."""


db = SQLAlchemy(model_class=Base)
login_manager = LoginManager()
csrf = CSRFProtect()
