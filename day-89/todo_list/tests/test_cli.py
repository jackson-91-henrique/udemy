"""Testes do comando de terminal que mostra as listas salvas no banco."""


def test_comando_listas_mostra_todas_as_listas_com_visibilidade(app, cliente_logado):
    cliente_logado.post("/api/listas", json={"nome": "Roteiro público", "publica": True})
    cliente_logado.post("/api/listas", json={"modelo": "rotina"})

    resultado = app.test_cli_runner().invoke(args=["listas"])

    assert resultado.exit_code == 0
    assert "Roteiro público" in resultado.output
    assert "PÚBLICA" in resultado.output
    assert "Rotina diária" in resultado.output
    assert "privada" in resultado.output
    assert "Ana Souza" in resultado.output
    assert "[ ] Beber um copo de água ao acordar" in resultado.output


def test_comando_listas_sem_dados(app):
    resultado = app.test_cli_runner().invoke(args=["listas"])

    assert resultado.exit_code == 0
    assert "Nenhuma lista salva" in resultado.output
