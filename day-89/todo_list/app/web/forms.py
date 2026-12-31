"""Formulários de cadastro e de entrada, com validação no servidor."""
from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError

from app.extensions import db
from app.models import Usuario


class CadastroForm(FlaskForm):
    nome = StringField(
        "Nome",
        validators=[
            DataRequired(message="Informe seu nome."),
            Length(min=2, max=80, message="Use entre 2 e 80 caracteres."),
        ],
    )
    email = StringField(
        "E-mail",
        validators=[
            DataRequired(message="Informe seu e-mail."),
            Email(message="Informe um e-mail válido."),
            Length(max=120, message="O e-mail é longo demais."),
        ],
    )
    senha = PasswordField(
        "Senha",
        validators=[
            DataRequired(message="Crie uma senha."),
            Length(min=8, max=128, message="Use uma senha com 8 a 128 caracteres."),
        ],
    )
    confirmar_senha = PasswordField(
        "Confirmar senha",
        validators=[
            DataRequired(message="Repita a senha."),
            EqualTo("senha", message="As senhas não coincidem."),
        ],
    )
    enviar = SubmitField("Criar conta")

    @staticmethod
    def validate_email(formulario, campo):
        """Validador embutido do WTForms: confere se o e-mail já está em uso."""
        email = campo.data.strip().lower()
        ja_existe = db.session.execute(db.select(Usuario.id).filter_by(email=email)).first()
        if ja_existe:
            raise ValidationError("Já existe uma conta com este e-mail. Tente entrar.")


class EntrarForm(FlaskForm):
    email = StringField(
        "E-mail",
        validators=[
            DataRequired(message="Informe seu e-mail."),
            Email(message="Informe um e-mail válido."),
        ],
    )
    senha = PasswordField("Senha", validators=[DataRequired(message="Informe sua senha.")])
    lembrar = BooleanField("Manter conectado neste dispositivo")
    enviar = SubmitField("Entrar")
