from flask_wtf import FlaskForm
from wtforms import BooleanField, EmailField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length


class RegisterForm(FlaskForm):
    name = StringField(
        "Nome completo",
        validators=[DataRequired(message="Informe seu nome."), Length(max=120)],
        render_kw={"autocomplete": "name"},
    )
    email = EmailField(
        "E-mail",
        validators=[
            DataRequired(message="Informe seu e-mail."),
            Email(message="Informe um e-mail válido."),
        ],
        render_kw={"autocomplete": "email"},
    )
    password = PasswordField(
        "Senha",
        validators=[
            DataRequired(message="Crie uma senha."),
            Length(min=6, message="Use pelo menos 6 caracteres."),
        ],
        render_kw={"autocomplete": "new-password"},
    )
    confirm_password = PasswordField(
        "Confirmar senha",
        validators=[
            DataRequired(message="Confirme a senha."),
            EqualTo("password", message="As senhas não conferem."),
        ],
        render_kw={"autocomplete": "new-password"},
    )
    submit = SubmitField("Criar conta")


class LoginForm(FlaskForm):
    email = EmailField(
        "E-mail",
        validators=[DataRequired(message="Informe seu e-mail.")],
        render_kw={"autocomplete": "email"},
    )
    password = PasswordField(
        "Senha",
        validators=[DataRequired(message="Informe sua senha.")],
        render_kw={"autocomplete": "current-password"},
    )
    remember_me = BooleanField("Manter conectado")
    submit = SubmitField("Entrar")
