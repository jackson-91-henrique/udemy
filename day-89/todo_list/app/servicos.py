"""Consultas usadas pelas páginas e pela API.

Regras de acesso:
- Listas privadas: só a pessoa dona pode ver e alterar.
- Listas públicas: qualquer pessoa pode ver e copiar; só a dona pode alterar.
"""
from sqlalchemy.orm import joinedload, selectinload

from app.extensions import db
from app.models import Lista, Tarefa


def _consulta_de_listas():
    """Carrega dono e tarefas juntos, evitando uma consulta extra por lista."""
    return db.select(Lista).options(joinedload(Lista.usuario), selectinload(Lista.tarefas))


def listas_do_usuario(usuario_id: int) -> list[Lista]:
    consulta = _consulta_de_listas().where(Lista.usuario_id == usuario_id).order_by(Lista.id)
    return list(db.session.execute(consulta).unique().scalars())


def listas_publicas() -> list[Lista]:
    consulta = _consulta_de_listas().where(Lista.publica.is_(True)).order_by(Lista.id.desc())
    return list(db.session.execute(consulta).unique().scalars())


def obter_lista_do_usuario(lista_id: int, usuario_id: int) -> Lista | None:
    """Para alterações: só devolve a lista se ela pertencer ao usuário."""
    lista = db.session.get(Lista, lista_id)
    if lista is None or lista.usuario_id != usuario_id:
        return None
    return lista


def obter_lista_visivel(lista_id: int, usuario_id: int | None) -> Lista | None:
    """Para leitura: devolve a lista se ela for pública ou se for da própria pessoa."""
    lista = db.session.get(Lista, lista_id)
    if lista is None:
        return None
    if lista.publica or (usuario_id is not None and lista.usuario_id == usuario_id):
        return lista
    return None


def obter_tarefa_do_usuario(tarefa_id: int, usuario_id: int) -> Tarefa | None:
    tarefa = db.session.get(Tarefa, tarefa_id)
    if tarefa is None or tarefa.lista.usuario_id != usuario_id:
        return None
    return tarefa
