"""Modelos do banco de dados: usuários, listas e tarefas."""
from datetime import datetime, timezone

from flask_login import UserMixin
from sqlalchemy import ForeignKey, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import Base, db, login_manager


def _agora_utc() -> datetime:
    return datetime.now(timezone.utc)


def primeiro_nome(nome: str) -> str:
    """Devolve só o primeiro nome, para exibir o autor sem expor o nome completo."""
    partes = nome.split()
    return partes[0] if partes else ""


class Usuario(UserMixin, Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String(256))
    criado_em: Mapped[datetime] = mapped_column(default=_agora_utc)

    listas: Mapped[list["Lista"]] = relationship(
        back_populates="usuario",
        cascade="all, delete-orphan",
        order_by="Lista.id",
    )

    def definir_senha(self, senha: str) -> None:
        """Guarda apenas o hash da senha, nunca a senha em texto puro."""
        self.senha_hash = generate_password_hash(senha)

    def verificar_senha(self, senha: str) -> bool:
        return check_password_hash(str(self.senha_hash), senha)

    def para_dict(self) -> dict:
        return {"id": self.id, "nome": self.nome, "email": self.email}


class Lista(Base):
    """Lista de tarefas.

    Privada (publica = False): somente a pessoa dona vê e altera.
    Pública (publica = True): aparece em Listas prontas para todas as pessoas;
    qualquer pessoa pode ver e copiar, mas só a dona pode alterar.
    """

    __tablename__ = "listas"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(100))
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    publica: Mapped[bool] = mapped_column(default=False, server_default=text("0"), index=True)

    usuario: Mapped[Usuario] = relationship(back_populates="listas")
    tarefas: Mapped[list["Tarefa"]] = relationship(
        back_populates="lista",
        cascade="all, delete-orphan",
        order_by="Tarefa.id",
    )

    def para_dict(self, usuario_atual_id: int | None = None) -> dict:
        """Dados da lista para a API. 'minha' indica se pertence à pessoa logada."""
        return {
            "id": self.id,
            "nome": self.nome,
            "publica": bool(self.publica),
            "minha": usuario_atual_id is not None and self.usuario_id == usuario_atual_id,
            "autor": primeiro_nome(self.usuario.nome) if self.usuario else "",
            "tarefas": [tarefa.para_dict() for tarefa in self.tarefas],
        }


class Tarefa(Base):
    __tablename__ = "tarefas"

    id: Mapped[int] = mapped_column(primary_key=True)
    texto: Mapped[str] = mapped_column(String(200))
    concluida: Mapped[bool] = mapped_column(default=False)
    lista_id: Mapped[int] = mapped_column(ForeignKey("listas.id"), index=True)

    lista: Mapped[Lista] = relationship(back_populates="tarefas")

    def para_dict(self) -> dict:
        return {"id": self.id, "texto": self.texto, "concluida": self.concluida}


@login_manager.user_loader
def carregar_usuario(identificador: str):
    return db.session.get(Usuario, int(identificador))
