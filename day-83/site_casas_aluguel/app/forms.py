"""Formulários (Flask-WTF). A validação de entrada fica aqui; a regra de negócio, em services."""
from flask_wtf import FlaskForm
from sqlalchemy import select
from wtforms import (
    BooleanField,
    IntegerField,
    PasswordField,
    RadioField,
    SelectField,
    StringField,
    TextAreaField,
)
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    NumberRange,
    Optional,
    ValidationError,
)

from .extensions import db
from .models import TIPOS, Usuario
from .utils import somente_digitos

# Opção "Não informar" evita forçar uma resposta que o anunciante não sabe.
OPCOES_SIM_NAO = [("sim", "Sim"), ("nao", "Não"), ("", "Não informar")]


class CadastroForm(FlaskForm):
    nome = StringField(
        "Nome completo",
        validators=[DataRequired(message="Informe seu nome."), Length(max=120)],
    )
    email = StringField(
        "E-mail",
        validators=[
            DataRequired(message="Informe seu e-mail."),
            Email(message="Digite um e-mail válido."),
            Length(max=160),
        ],
        render_kw={"type": "email", "autocomplete": "email"},
    )
    senha = PasswordField(
        "Senha",
        validators=[
            DataRequired(message="Crie uma senha."),
            Length(min=6, max=128, message="A senha precisa ter pelo menos 6 caracteres."),
        ],
        render_kw={"autocomplete": "new-password"},
    )
    confirmar_senha = PasswordField(
        "Confirme a senha",
        validators=[
            DataRequired(message="Confirme a senha."),
            EqualTo("senha", message="As senhas não coincidem."),
        ],
        render_kw={"autocomplete": "new-password"},
    )

    def validate_email(self, campo):
        email = campo.data.strip().lower()
        if db.session.scalar(select(Usuario.id).where(Usuario.email == email)):
            raise ValidationError("Este e-mail já tem uma conta. Tente entrar.")


class LoginForm(FlaskForm):
    email = StringField(
        "E-mail",
        validators=[DataRequired(message="Informe seu e-mail.")],
        render_kw={"type": "email", "autocomplete": "email"},
    )
    senha = PasswordField(
        "Senha",
        validators=[DataRequired(message="Informe sua senha.")],
        render_kw={"autocomplete": "current-password"},
    )
    lembrar = BooleanField("Manter conectado")


class PerfilForm(FlaskForm):
    nome = StringField(
        "Nome completo",
        validators=[DataRequired(message="Informe seu nome."), Length(max=120)],
    )
    telefone = StringField(
        "Telefone (opcional)",
        validators=[Optional(), Length(max=20)],
        render_kw={"type": "tel", "inputmode": "tel", "placeholder": "(31) 99999-0000"},
    )
    remover_foto = BooleanField("Remover foto de perfil")

    def validate_telefone(self, campo):
        if len(somente_digitos(campo.data)) not in (10, 11):
            raise ValidationError("Informe o telefone com DDD (10 ou 11 números).")


class CasaForm(FlaskForm):
    # 1. Identificação
    nome = StringField(
        "Nome do lugar",
        validators=[Optional(), Length(max=120)],
        render_kw={"placeholder": "Ex.: Casa dos Girassóis"},
    )
    localizacao = StringField(
        "Localização (endereço ou referência)",
        validators=[Optional(), Length(max=200)],
        render_kw={"placeholder": "Ex.: Rua das Acácias, 120"},
    )
    bairro = StringField(
        "Bairro",
        validators=[Optional(), Length(max=100)],
        render_kw={"list": "lista-bairros", "autocomplete": "off", "placeholder": "Ex.: Jardim das Flores"},
    )

    # 2. O imóvel
    tipo = SelectField("Tipo de imóvel", choices=[(t, t) for t in TIPOS], default="Casa",
                       validators=[DataRequired()])
    quartos = IntegerField("Quartos", validators=[Optional(), NumberRange(min=0, max=50)])
    banheiros = IntegerField("Banheiros", validators=[Optional(), NumberRange(min=0, max=50)])
    vagas = IntegerField("Vagas de carro", validators=[Optional(), NumberRange(min=0, max=50)])
    area_m2 = IntegerField("Área (m²)", validators=[Optional(), NumberRange(min=1, max=100000)])
    descricao = TextAreaField(
        "Descrição",
        validators=[Optional(), Length(max=2000)],
        render_kw={"rows": 4, "placeholder": "Conte o que tem de bom: vizinhança, espaço, o que está incluso..."},
    )

    # 3. Estrutura (respostas sim/não)
    tem_garagem = RadioField("Tem garagem?", choices=OPCOES_SIM_NAO, default="",
                             validators=[Optional()])
    agua_separada = RadioField("Água separada (medidor próprio)?", choices=OPCOES_SIM_NAO,
                               default="", validators=[Optional()])
    luz_separada = RadioField("Luz separada (medidor próprio)?", choices=OPCOES_SIM_NAO,
                              default="", validators=[Optional()])
    portao = RadioField("Tem portão?", choices=OPCOES_SIM_NAO, default="", validators=[Optional()])
    lote = RadioField(
        "Lote",
        choices=[("independente", "Independente"), ("dividido", "Dividido")],
        default="",
        validators=[Optional()],
    )
    mobiliada = RadioField("Mobiliada?", choices=OPCOES_SIM_NAO, default="", validators=[Optional()])
    aceita_pets = RadioField("Aceita pets?", choices=OPCOES_SIM_NAO, default="", validators=[Optional()])

    # 4. Aluguel e contato
    valor_aluguel = IntegerField(
        "Valor do aluguel (R$ por mês)",
        validators=[
            DataRequired(message="Informe o valor do aluguel."),
            NumberRange(min=1, max=1000000, message="Informe um valor entre R$ 1 e R$ 1.000.000."),
        ],
        render_kw={"min": 1, "step": 1, "placeholder": "Ex.: 1500"},
    )
    telefone_contato = StringField(
        "Telefone para contato",
        validators=[DataRequired(message="Informe um telefone para contato."), Length(max=20)],
        render_kw={"type": "tel", "inputmode": "tel", "placeholder": "(31) 99999-0000"},
    )
    status = RadioField(
        "Situação do anúncio",
        choices=[("disponivel", "Casa para alugar"), ("alugada", "Casa alugada")],
        default="disponivel",
        validators=[DataRequired()],
    )

    def validate_telefone_contato(self, campo):
        if len(somente_digitos(campo.data)) not in (10, 11):
            raise ValidationError("Informe o telefone com DDD (10 ou 11 números).")

    def validate(self, extra_validators=None):
        valido = super().validate(extra_validators=extra_validators)
        if valido and not (self.nome.data or "").strip() and not (self.localizacao.data or "").strip():
            self.localizacao.errors = list(self.localizacao.errors) + [
                "Informe o nome do lugar, a localização ou os dois."
            ]
            valido = False
        return valido
