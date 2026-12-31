"""Horários: o banco guarda em UTC e o site mostra no fuso de Brasília."""
from datetime import datetime, timezone

import pytest

from app import create_app
from app.extensions import db
from app.models import Order, User
from app.utils import formatar_datahora


def test_horario_utc_vira_horario_de_brasilia():
    """Pedido 44: 21:33 em UTC é 18:33 em Brasília (o relógio do computador)."""
    assert formatar_datahora(datetime(2026, 12, 30, 21, 33, tzinfo=timezone.utc), "America/Sao_Paulo") == "30/12/2026, 18:33"


def test_horario_sem_fuso_e_tratado_como_utc():
    assert formatar_datahora(datetime(2026, 12, 30, 21, 33), "America/Sao_Paulo") == "30/12/2026, 18:33"


def test_data_vazia_devolve_texto_vazio():
    assert formatar_datahora(None, "America/Sao_Paulo") == ""


def test_pagina_de_pedidos_mostra_o_horario_local(app, cliente_logado):
    with app.app_context():
        usuario = db.session.scalar(db.select(User).where(User.email == "ana@gmail.com"))
        pedido = Order(
            user_id=usuario.id,
            total_cents=8990,
            status="paid",
            created_at=datetime(2026, 12, 30, 21, 33, tzinfo=timezone.utc),
        )
        db.session.add(pedido)
        db.session.commit()
    html = cliente_logado.get("/minha-conta/pedidos").get_data(as_text=True)
    assert "30/12/2026, 18:33" in html
    assert "21:33" not in html


def test_fuso_invalido_impede_iniciar(tmp_path):
    with pytest.raises(RuntimeError, match="FUSO_HORARIO inválido"):
        create_app({"FUSO_HORARIO": "Nao/Existe", "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'f.db').as_posix()}"})


def test_mensagem_de_fuso_orienta_instalar_o_tzdata(tmp_path):
    """No Windows, a falta da base de fusos aparecia como 'FUSO_HORARIO inválido' sem explicação."""
    with pytest.raises(RuntimeError, match="python -m pip install -r requirements.txt"):
        create_app({"FUSO_HORARIO": "America/Nao_Existe", "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'f.db').as_posix()}"})
