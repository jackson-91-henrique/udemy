"""Modelos do banco de dados (SQLAlchemy).

Tabelas: usuarios, casas, fotos e favoritos.
"""
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager

STATUS = {
    "disponivel": "Casa para alugar",
    "alugada": "Casa alugada",
}

TIPOS = ["Casa", "Sobrado", "Apartamento", "Kitnet", "Chácara", "Outro"]


def agora():
    return datetime.now(timezone.utc)


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False, unique=True, index=True)
    senha_hash = db.Column(db.String(255), nullable=False)
    telefone = db.Column(db.String(20))
    foto_perfil = db.Column(db.String(255))  # ex.: "perfis/abc.jpg" (opcional)
    criado_em = db.Column(db.DateTime, default=agora, nullable=False)

    casas = db.relationship(
        "Casa", back_populates="proprietario", cascade="all, delete-orphan"
    )
    favoritos = db.relationship(
        "Favorito", back_populates="usuario", cascade="all, delete-orphan"
    )

    def definir_senha(self, senha):
        self.senha_hash = generate_password_hash(senha)

    def verificar_senha(self, senha):
        return check_password_hash(self.senha_hash, senha)

    @property
    def primeiro_nome(self):
        return self.nome.split()[0]

    @property
    def iniciais(self):
        partes = self.nome.split()
        if len(partes) == 1:
            return partes[0][:2].upper()
        return (partes[0][0] + partes[-1][0]).upper()


class Casa(db.Model):
    __tablename__ = "casas"

    id = db.Column(db.Integer, primary_key=True)
    proprietario_id = db.Column(
        db.Integer, db.ForeignKey("usuarios.id"), nullable=False, index=True
    )

    # Identificação: pelo menos "nome" ou "localizacao" é obrigatório (regra no formulário)
    nome = db.Column(db.String(120))
    localizacao = db.Column(db.String(200))
    bairro = db.Column(db.String(100), index=True)

    tipo = db.Column(db.String(30), nullable=False, default="Casa")
    descricao = db.Column(db.Text)
    valor_aluguel = db.Column(db.Integer, nullable=False, index=True)  # em reais
    telefone_contato = db.Column(db.String(20), nullable=False)  # só dígitos

    quartos = db.Column(db.Integer)
    banheiros = db.Column(db.Integer)
    vagas = db.Column(db.Integer)
    area_m2 = db.Column(db.Integer)

    # Respostas "sim/não". None = o anunciante não informou.
    tem_garagem = db.Column(db.Boolean)
    agua_separada = db.Column(db.Boolean)
    luz_separada = db.Column(db.Boolean)
    portao = db.Column(db.Boolean)
    mobiliada = db.Column(db.Boolean)
    aceita_pets = db.Column(db.Boolean)
    lote = db.Column(db.String(15))  # "independente" | "dividido" | None

    status = db.Column(db.String(15), nullable=False, default="disponivel", index=True)
    visualizacoes = db.Column(db.Integer, nullable=False, default=0)
    criado_em = db.Column(db.DateTime, default=agora, nullable=False)
    atualizado_em = db.Column(db.DateTime, default=agora, onupdate=agora, nullable=False)

    proprietario = db.relationship("Usuario", back_populates="casas")
    fotos = db.relationship(
        "Foto",
        back_populates="casa",
        cascade="all, delete-orphan",
        order_by="Foto.ordem",
    )
    favoritos = db.relationship(
        "Favorito", back_populates="casa", cascade="all, delete-orphan"
    )

    @property
    def titulo(self):
        return self.nome or self.localizacao or self.bairro or self.tipo

    @property
    def capa(self):
        """Primeira foto da lista (a 'capa'). None se não houver fotos."""
        return self.fotos[0] if self.fotos else None

    @property
    def disponivel(self):
        return self.status == "disponivel"


class Foto(db.Model):
    __tablename__ = "fotos"

    id = db.Column(db.Integer, primary_key=True)
    casa_id = db.Column(db.Integer, db.ForeignKey("casas.id"), nullable=False, index=True)
    arquivo = db.Column(db.String(255), nullable=False)  # relativo a static/fotos
    ordem = db.Column(db.Integer, nullable=False, default=0)
    criado_em = db.Column(db.DateTime, default=agora, nullable=False)

    casa = db.relationship("Casa", back_populates="fotos")


class Favorito(db.Model):
    __tablename__ = "favoritos"
    __table_args__ = (
        db.UniqueConstraint("usuario_id", "casa_id", name="uq_favorito_usuario_casa"),
    )

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False, index=True)
    casa_id = db.Column(db.Integer, db.ForeignKey("casas.id"), nullable=False, index=True)
    criado_em = db.Column(db.DateTime, default=agora, nullable=False)

    usuario = db.relationship("Usuario", back_populates="favoritos")
    casa = db.relationship("Casa", back_populates="favoritos")


@login_manager.user_loader
def carregar_usuario(user_id):
    return db.session.get(Usuario, int(user_id))
