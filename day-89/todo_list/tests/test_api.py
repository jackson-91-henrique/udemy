"""Testes da API JSON: listas, tarefas, modelos, importação e isolamento entre contas."""
from tests.conftest import criar_usuario, entrar


def test_rotas_de_escrita_exigem_login(client):
    resposta = client.get("/api/listas")

    assert resposta.status_code == 401
    assert "erro" in resposta.get_json()


def test_modelos_sao_publicos(client):
    resposta = client.get("/api/modelos")
    modelos = resposta.get_json()

    assert resposta.status_code == 200
    assert len(modelos) >= 4
    for modelo in modelos:
        assert {"id", "nome", "descricao", "tarefas"} <= modelo.keys()
        assert len(modelo["tarefas"]) > 0


def test_criar_lista_vazia(cliente_logado):
    resposta = cliente_logado.post("/api/listas", json={"nome": "  Trabalho   de casa "})

    assert resposta.status_code == 201
    assert resposta.get_json()["nome"] == "Trabalho de casa"
    assert resposta.get_json()["tarefas"] == []


def test_criar_lista_a_partir_de_modelo(cliente_logado):
    resposta = cliente_logado.post("/api/listas", json={"modelo": "compras"})
    dados = resposta.get_json()

    assert resposta.status_code == 201
    assert dados["nome"] == "Lista de compras"
    assert len(dados["tarefas"]) == 9


def test_modelo_inexistente_retorna_erro(cliente_logado):
    resposta = cliente_logado.post("/api/listas", json={"modelo": "nao-existe"})

    assert resposta.status_code == 400


def test_nome_vazio_retorna_erro(cliente_logado):
    resposta = cliente_logado.post("/api/listas", json={"nome": "   "})

    assert resposta.status_code == 400
    assert "nome" in resposta.get_json()["erro"]


def test_ciclo_completo_de_tarefas(cliente_logado):
    lista = cliente_logado.post("/api/listas", json={"nome": "Estudos"}).get_json()

    tarefa = cliente_logado.post(
        f"/api/listas/{lista['id']}/tarefas", json={"texto": "Ler capítulo 3"}
    )
    assert tarefa.status_code == 201
    tarefa_id = tarefa.get_json()["id"]

    marcada = cliente_logado.patch(f"/api/tarefas/{tarefa_id}", json={"concluida": True})
    assert marcada.get_json()["concluida"] is True

    listas = cliente_logado.get("/api/listas").get_json()
    assert listas[0]["tarefas"][0]["concluida"] is True

    assert cliente_logado.delete(f"/api/tarefas/{tarefa_id}").status_code == 204
    assert cliente_logado.get("/api/listas").get_json()[0]["tarefas"] == []


def test_texto_de_tarefa_longo_demais_e_recusado(cliente_logado):
    lista = cliente_logado.post("/api/listas", json={"nome": "Teste"}).get_json()

    resposta = cliente_logado.post(
        f"/api/listas/{lista['id']}/tarefas", json={"texto": "x" * 201}
    )

    assert resposta.status_code == 400


def test_campo_concluida_precisa_ser_booleano(cliente_logado):
    lista = cliente_logado.post("/api/listas", json={"modelo": "rotina"}).get_json()
    tarefa_id = lista["tarefas"][0]["id"]

    resposta = cliente_logado.patch(f"/api/tarefas/{tarefa_id}", json={"concluida": "sim"})

    assert resposta.status_code == 400


def test_limpar_concluidas_mantem_as_pendentes(cliente_logado):
    lista = cliente_logado.post("/api/listas", json={"modelo": "rotina"}).get_json()
    primeira, segunda = lista["tarefas"][0]["id"], lista["tarefas"][1]["id"]
    cliente_logado.patch(f"/api/tarefas/{primeira}", json={"concluida": True})

    resposta = cliente_logado.post(f"/api/listas/{lista['id']}/limpar-concluidas")
    restantes = [tarefa["id"] for tarefa in resposta.get_json()["tarefas"]]

    assert primeira not in restantes
    assert segunda in restantes
    assert len(restantes) == 5


def test_excluir_lista_remove_suas_tarefas(cliente_logado):
    lista = cliente_logado.post("/api/listas", json={"modelo": "viagem"}).get_json()

    assert cliente_logado.delete(f"/api/listas/{lista['id']}").status_code == 204
    assert cliente_logado.get("/api/listas").get_json() == []


def test_importar_listas_criadas_sem_conta(cliente_logado):
    resposta = cliente_logado.post("/api/listas/importar", json={"listas": [
        {"nome": "Mercado", "tarefas": [{"texto": "Leite", "concluida": True}, {"texto": "Pão"}]},
        {"nome": "Ideias", "tarefas": []},
    ]})
    dados = resposta.get_json()

    assert resposta.status_code == 201
    assert [lista["nome"] for lista in dados] == ["Mercado", "Ideias"]
    assert dados[0]["tarefas"][0]["concluida"] is True
    assert dados[0]["tarefas"][1]["concluida"] is False
    assert len(cliente_logado.get("/api/listas").get_json()) == 2


def test_importacao_invalida_nao_salva_nada(cliente_logado):
    resposta = cliente_logado.post("/api/listas/importar", json={"listas": [
        {"nome": "Valida", "tarefas": []},
        {"nome": "", "tarefas": []},
    ]})

    assert resposta.status_code == 400
    assert cliente_logado.get("/api/listas").get_json() == []


def test_uma_conta_nao_acessa_listas_de_outra(app, client):
    criar_usuario(app, nome="Ana", email="ana@exemplo.com")
    criar_usuario(app, nome="Beto", email="beto@exemplo.com")

    entrar(client, email="ana@exemplo.com")
    lista_da_ana = client.post("/api/listas", json={"nome": "Privada"}).get_json()
    tarefa_da_ana = client.post(
        f"/api/listas/{lista_da_ana['id']}/tarefas", json={"texto": "Segredo"}
    ).get_json()
    client.post("/sair")

    entrar(client, email="beto@exemplo.com")
    assert client.delete(f"/api/listas/{lista_da_ana['id']}").status_code == 404
    assert client.post(
        f"/api/listas/{lista_da_ana['id']}/tarefas", json={"texto": "Invasão"}
    ).status_code == 404
    assert client.patch(
        f"/api/tarefas/{tarefa_da_ana['id']}", json={"concluida": True}
    ).status_code == 404
    assert client.get("/api/listas").get_json() == []


def test_sessao_informa_o_usuario_logado(cliente_logado):
    dados = cliente_logado.get("/api/sessao").get_json()

    assert dados["autenticado"] is True
    assert dados["usuario"]["nome"] == "Ana Souza"


def test_csrf_bloqueia_escrita_sem_token(app, cliente_logado):
    app.config["WTF_CSRF_ENABLED"] = True
    try:
        resposta = cliente_logado.post("/api/listas", json={"nome": "Sem token"})
        assert resposta.status_code == 400
        assert "sessão expirou" in resposta.get_json()["erro"]
    finally:
        app.config["WTF_CSRF_ENABLED"] = False
