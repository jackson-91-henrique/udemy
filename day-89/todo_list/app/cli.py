"""Comandos de terminal para conferir o que está salvo no banco de dados.

Uso, com o venv ativado e dentro da pasta todo_list:
    flask --app run listas
"""
from app.extensions import db
from app.models import Lista


def registrar_comandos(app) -> None:
    @app.cli.command("listas")
    def listar_listas():
        """Mostra todas as listas do banco, com dono, visibilidade e tarefas."""
        consulta = db.select(Lista).order_by(Lista.usuario_id, Lista.id)
        listas = list(db.session.execute(consulta).scalars())
        if not listas:
            print("Nenhuma lista salva no banco ainda.")
            return

        print(f"{len(listas)} lista(s) salva(s) no banco de dados.\n")
        for lista in listas:
            visibilidade = "PÚBLICA" if lista.publica else "privada"
            concluidas = sum(1 for tarefa in lista.tarefas if tarefa.concluida)
            dono = lista.usuario
            print(f"[{lista.id}] {lista.nome} | {visibilidade} | dono: {dono.nome} <{dono.email}>")
            print(f"    {concluidas} de {len(lista.tarefas)} tarefas concluídas")
            for tarefa in lista.tarefas:
                marca = "x" if tarefa.concluida else " "
                print(f"    [{marca}] {tarefa.texto}")
            print()
