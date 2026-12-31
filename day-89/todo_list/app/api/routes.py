"""API JSON do Todo List.

Regras de acesso:
- Listas privadas: só a pessoa dona vê e altera.
- Listas públicas: qualquer pessoa vê e pode copiar; só a dona altera.
- Recurso de outra pessoa que não é público responde 404.
"""
from flask import abort, jsonify, request
from flask_login import current_user, login_required

from app.api import api_bp
from app.extensions import db
from app.listas_prontas import MODELOS_PRONTOS, obter_modelo
from app.models import Lista, Tarefa
from app.servicos import (
    listas_do_usuario,
    listas_publicas,
    obter_lista_do_usuario,
    obter_lista_visivel,
    obter_tarefa_do_usuario,
)

NOME_MAX = 100
TEXTO_MAX = 200
IMPORTACAO_LISTAS_MAX = 50
IMPORTACAO_TAREFAS_MAX = 200


def _corpo_json() -> dict:
    dados = request.get_json(silent=True)
    return dados if isinstance(dados, dict) else {}


def _usuario_atual_id() -> int | None:
    return current_user.id if current_user.is_authenticated else None


def _erro(mensagem: str, status: int = 400):
    return jsonify(erro=mensagem), status


def _texto_valido(valor, limite: int) -> str | None:
    """Normaliza espaços e valida o tamanho. Devolve None se o texto for inválido."""
    if not isinstance(valor, str):
        return None
    texto = " ".join(valor.split())
    return texto if 0 < len(texto) <= limite else None


def _publica_recebida(dados: dict, obrigatorio: bool = False) -> bool | None:
    """Lê o campo 'publica'. Ausente vira False (ou inválido, se obrigatório).

    Devolve None quando o valor não é verdadeiro/falso.
    """
    if "publica" not in dados:
        return None if obrigatorio else False
    valor = dados["publica"]
    return valor if isinstance(valor, bool) else None


def _lista_importada(item, usuario_id: int) -> Lista | None:
    if not isinstance(item, dict):
        return None
    nome = _texto_valido(item.get("nome"), NOME_MAX)
    tarefas = item.get("tarefas", [])
    if nome is None or not isinstance(tarefas, list) or len(tarefas) > IMPORTACAO_TAREFAS_MAX:
        return None

    lista = Lista(nome=nome, usuario_id=usuario_id, publica=False)
    for registro in tarefas:
        texto = _texto_valido(registro.get("texto") if isinstance(registro, dict) else None, TEXTO_MAX)
        if texto is None:
            return None
        concluida = registro.get("concluida") is True
        lista.tarefas.append(Tarefa(texto=texto, concluida=concluida))
    return lista


@api_bp.get("/sessao")
def sessao():
    if current_user.is_authenticated:
        return jsonify(autenticado=True, usuario=current_user.para_dict())
    return jsonify(autenticado=False, usuario=None)


@api_bp.get("/modelos")
def modelos():
    return jsonify(MODELOS_PRONTOS)


@api_bp.get("/listas/publicas")
def listar_publicas():
    """Listas públicas de todas as pessoas. Não exige login."""
    return jsonify([lista.para_dict(_usuario_atual_id()) for lista in listas_publicas()])


@api_bp.get("/listas")
@login_required
def listar_listas():
    return jsonify([lista.para_dict(current_user.id) for lista in listas_do_usuario(current_user.id)])


@api_bp.get("/listas/<int:lista_id>")
def detalhar_lista(lista_id: int):
    lista = obter_lista_visivel(lista_id, _usuario_atual_id())
    if lista is None:
        abort(404)
    return jsonify(lista.para_dict(_usuario_atual_id()))


@api_bp.post("/listas")
@login_required
def criar_lista():
    dados = _corpo_json()
    publica = _publica_recebida(dados)
    if publica is None:
        return _erro("O campo 'publica' deve ser verdadeiro ou falso.")

    modelo = None
    if dados.get("modelo"):
        modelo = obter_modelo(dados["modelo"])
        if modelo is None:
            return _erro("O modelo escolhido não existe mais.")

    nome_padrao = modelo["nome"] if modelo else ""
    nome = _texto_valido(dados.get("nome") or nome_padrao, NOME_MAX)
    if nome is None:
        return _erro(f"Informe um nome para a lista (até {NOME_MAX} caracteres).")

    lista = Lista(nome=nome, usuario_id=current_user.id, publica=publica)
    if modelo:
        lista.tarefas = [Tarefa(texto=texto, concluida=False) for texto in modelo["tarefas"]]
    db.session.add(lista)
    db.session.commit()
    return jsonify(lista.para_dict(current_user.id)), 201


@api_bp.patch("/listas/<int:lista_id>")
@login_required
def atualizar_lista(lista_id: int):
    """Altera a visibilidade da lista (pública ou privada). Só a dona pode alterar."""
    lista = obter_lista_do_usuario(lista_id, current_user.id)
    if lista is None:
        abort(404)
    publica = _publica_recebida(_corpo_json(), obrigatorio=True)
    if publica is None:
        return _erro("Informe 'publica' como verdadeiro ou falso.")

    lista.publica = publica
    db.session.commit()
    return jsonify(lista.para_dict(current_user.id))


@api_bp.post("/listas/<int:lista_id>/copiar")
@login_required
def copiar_lista(lista_id: int):
    """Cria uma cópia de uma lista visível (pública ou própria). A cópia começa com tarefas pendentes."""
    origem = obter_lista_visivel(lista_id, current_user.id)
    if origem is None:
        abort(404)
    publica = _publica_recebida(_corpo_json())
    if publica is None:
        return _erro("O campo 'publica' deve ser verdadeiro ou falso.")

    copia = Lista(nome=origem.nome, usuario_id=current_user.id, publica=publica)
    copia.tarefas = [Tarefa(texto=tarefa.texto, concluida=False) for tarefa in origem.tarefas]
    db.session.add(copia)
    db.session.commit()
    return jsonify(copia.para_dict(current_user.id)), 201


@api_bp.delete("/listas/<int:lista_id>")
@login_required
def excluir_lista(lista_id: int):
    lista = obter_lista_do_usuario(lista_id, current_user.id)
    if lista is None:
        abort(404)
    db.session.delete(lista)
    db.session.commit()
    return "", 204


@api_bp.post("/listas/<int:lista_id>/tarefas")
@login_required
def adicionar_tarefa(lista_id: int):
    lista = obter_lista_do_usuario(lista_id, current_user.id)
    if lista is None:
        abort(404)
    texto = _texto_valido(_corpo_json().get("texto"), TEXTO_MAX)
    if texto is None:
        return _erro(f"Digite o texto da tarefa (até {TEXTO_MAX} caracteres).")

    tarefa = Tarefa(texto=texto, concluida=False, lista=lista)
    db.session.add(tarefa)
    db.session.commit()
    return jsonify(tarefa.para_dict()), 201


@api_bp.post("/listas/<int:lista_id>/limpar-concluidas")
@login_required
def limpar_concluidas(lista_id: int):
    lista = obter_lista_do_usuario(lista_id, current_user.id)
    if lista is None:
        abort(404)
    for tarefa in [item for item in lista.tarefas if item.concluida]:
        db.session.delete(tarefa)
    db.session.commit()
    return jsonify(lista.para_dict(current_user.id))


@api_bp.post("/listas/importar")
@login_required
def importar_listas():
    """Recebe as listas criadas sem conta (guardadas no navegador) e salva na conta como privadas."""
    recebidas = _corpo_json().get("listas")
    if not isinstance(recebidas, list) or not 0 < len(recebidas) <= IMPORTACAO_LISTAS_MAX:
        return _erro(f"Envie de 1 a {IMPORTACAO_LISTAS_MAX} listas para importar.")

    novas_listas = []
    for item in recebidas:
        lista = _lista_importada(item, current_user.id)
        if lista is None:
            return _erro("Há listas inválidas no arquivo de importação.")
        novas_listas.append(lista)

    db.session.add_all(novas_listas)
    db.session.commit()
    return jsonify([lista.para_dict(current_user.id) for lista in novas_listas]), 201


@api_bp.patch("/tarefas/<int:tarefa_id>")
@login_required
def atualizar_tarefa(tarefa_id: int):
    tarefa = obter_tarefa_do_usuario(tarefa_id, current_user.id)
    if tarefa is None:
        abort(404)

    dados = _corpo_json()
    if "concluida" in dados:
        if not isinstance(dados["concluida"], bool):
            return _erro("O campo 'concluida' deve ser verdadeiro ou falso.")
        tarefa.concluida = dados["concluida"]
    if "texto" in dados:
        texto = _texto_valido(dados["texto"], TEXTO_MAX)
        if texto is None:
            return _erro(f"O texto da tarefa deve ter de 1 a {TEXTO_MAX} caracteres.")
        tarefa.texto = texto

    db.session.commit()
    return jsonify(tarefa.para_dict())


@api_bp.delete("/tarefas/<int:tarefa_id>")
@login_required
def excluir_tarefa(tarefa_id: int):
    tarefa = obter_tarefa_do_usuario(tarefa_id, current_user.id)
    if tarefa is None:
        abort(404)
    db.session.delete(tarefa)
    db.session.commit()
    return "", 204
