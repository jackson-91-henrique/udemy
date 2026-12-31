from datetime import date, timedelta

import pytest

from app.automacao import gerar_escala
from app.cadastro import alterar_senha_medico, cadastrar_medico, remover_medico
from app.erros import ServicoErro
from app.extensions import db
from app.models import Medico, Plantao
from app.servicos import executar_troca

SENHA_NOVA = "senha-forte-1"


def _dados(**alteracoes):
    dados = {
        "nome": "Dra. Teste Nova",
        "crm_numero": "123.456",
        "uf": "sp",
        "especialidade": "Pediatria",
        "senha": SENHA_NOVA,
        "confirmar_senha": SENHA_NOVA,
    }
    dados.update(alteracoes)
    return dados


# ----- Cadastro -----

def test_cadastra_medico_completo_com_crm_normalizado(app):
    medico = cadastrar_medico(_dados())
    assert medico.id is not None
    assert medico.crm == "CRM/SP 123456"
    assert medico.especialidade == "Pediatria"
    assert medico.ativo is True
    assert medico.verificar_senha(SENHA_NOVA)
    assert not medico.verificar_senha("outra-senha")


def test_especialidade_vazia_usa_padrao(app):
    assert cadastrar_medico(_dados(especialidade="   ")).especialidade == "Clínica geral"


@pytest.mark.parametrize("alteracao", [
    {"crm_numero": "12"},
    {"uf": "XX"},
    {"nome": "Ab"},
    {"senha": "curta", "confirmar_senha": "curta"},
    {"confirmar_senha": "outra-senha-1"},
])
def test_cadastro_rejeita_dados_invalidos(app, alteracao):
    with pytest.raises(ServicoErro) as exc:
        cadastrar_medico(_dados(**alteracao))
    assert exc.value.codigo == "DADOS_INVALIDOS"
    assert Medico.query.filter_by(nome="Dra. Teste Nova").count() == 0


def test_crm_repetido_e_recusado(app):
    cadastrar_medico(_dados())
    with pytest.raises(ServicoErro) as exc:
        cadastrar_medico(_dados(nome="Outra Pessoa", crm_numero="123456", uf="SP"))
    assert exc.value.codigo == "CRM_DUPLICADO"


# ----- Remoção -----

def test_remover_sem_historico_exclui_e_libera_plantoes(medicos):
    alvo = medicos[0]
    gerar_escala(2027, 11)
    futuros = Plantao.query.filter_by(medico_id=alvo.id).count()
    assert futuros > 0
    vagas_antes = Plantao.query.filter(Plantao.medico_id.is_(None)).count()

    resultado = remover_medico(alvo.id)

    assert resultado["acao"] == "excluido"
    assert resultado["plantoes_liberados"] == futuros
    assert db.session.get(Medico, alvo.id) is None
    vagas = Plantao.query.filter(Plantao.medico_id.is_(None)).all()
    assert len(vagas) == vagas_antes + futuros
    liberadas = [v for v in vagas if v.status == "proposto" and v.origem == "automatico"]
    assert len(liberadas) >= futuros


def test_remover_com_historico_arquiva_e_mantem_plantao_passado(medicos):
    alvo = medicos[0]
    passado = Plantao(data=date.today() - timedelta(days=10), tipo="normal", horas=8,
                      medico_id=alvo.id, status="confirmado", origem="automatico")
    db.session.add(passado)
    db.session.commit()

    resultado = remover_medico(alvo.id)

    assert resultado["acao"] == "arquivado"
    arquivado = db.session.get(Medico, alvo.id)
    assert arquivado is not None and arquivado.ativo is False
    assert db.session.get(Plantao, passado.id).medico_id == alvo.id


# ----- Troca de senha -----

def test_altera_senha_com_senha_atual(app):
    medico = cadastrar_medico(_dados())
    alterar_senha_medico(medico.id, {
        "senha_atual": SENHA_NOVA,
        "senha_nova": "nova-senha-2027",
        "confirmar_senha": "nova-senha-2027",
    })
    db.session.refresh(medico)
    assert medico.verificar_senha("nova-senha-2027")
    assert not medico.verificar_senha(SENHA_NOVA)


def test_senha_atual_incorreta_e_recusada(app):
    medico = cadastrar_medico(_dados())
    with pytest.raises(ServicoErro) as exc:
        alterar_senha_medico(medico.id, {
            "senha_atual": "errada-123",
            "senha_nova": "nova-senha-2027",
            "confirmar_senha": "nova-senha-2027",
        })
    assert exc.value.codigo == "SENHA_INVALIDA"
    db.session.refresh(medico)
    assert medico.verificar_senha(SENHA_NOVA)


def test_nova_senha_igual_a_atual_e_recusada(app):
    medico = cadastrar_medico(_dados())
    with pytest.raises(ServicoErro) as exc:
        alterar_senha_medico(medico.id, {
            "senha_atual": SENHA_NOVA,
            "senha_nova": SENHA_NOVA,
            "confirmar_senha": SENHA_NOVA,
        })
    assert exc.value.codigo == "SENHA_REPETIDA"


def test_nova_senha_curta_e_recusada(app):
    medico = cadastrar_medico(_dados())
    with pytest.raises(ServicoErro) as exc:
        alterar_senha_medico(medico.id, {
            "senha_atual": SENHA_NOVA,
            "senha_nova": "curta",
            "confirmar_senha": "curta",
        })
    assert exc.value.codigo == "DADOS_INVALIDOS"


def test_troca_passa_a_exigir_a_senha_nova(medicos):
    origem, destino = medicos[0], medicos[1]
    alterar_senha_medico(origem.id, {
        "senha_atual": "123456",
        "senha_nova": "nova-senha-2027",
        "confirmar_senha": "nova-senha-2027",
    })
    janeiro = date(2027, 1, 10)
    plantao = Plantao(data=janeiro, tipo="normal", horas=8, medico_id=origem.id,
                      status="confirmado", origem="automatico")
    db.session.add(plantao)
    db.session.add(Plantao(data=janeiro - timedelta(days=3), tipo="normal", horas=8,
                           medico_id=destino.id, status="confirmado", origem="automatico"))
    db.session.commit()

    with pytest.raises(ServicoErro) as exc:
        executar_troca(plantao.id, destino.id, "123456", "123456")
    assert exc.value.codigo == "SENHA_INVALIDA"

    troca = executar_troca(plantao.id, destino.id, "nova-senha-2027", "123456")
    assert troca.exigiu_senhas is True


# ----- Rotas da API -----

def test_api_cadastra_medico_e_aparece_na_lista(client, medicos):
    r = client.post("/api/medicos", json=_dados())
    assert r.status_code == 201
    assert r.get_json()["crm"] == "CRM/SP 123456"
    nomes = [m["nome"] for m in client.get("/api/medicos").get_json()]
    assert "Dra. Teste Nova" in nomes


def test_api_recusa_crm_repetido(client, medicos):
    client.post("/api/medicos", json=_dados())
    r = client.post("/api/medicos", json=_dados(nome="Outra Pessoa"))
    assert r.status_code == 422
    assert r.get_json()["codigo"] == "CRM_DUPLICADO"


def test_api_recusa_senha_curta(client, medicos):
    r = client.post("/api/medicos", json=_dados(senha="123", confirmar_senha="123"))
    assert r.status_code == 400


def test_api_altera_senha(client, medicos):
    medico_id = client.post("/api/medicos", json=_dados()).get_json()["id"]
    r = client.post(f"/api/medicos/{medico_id}/senha", json={
        "senha_atual": "errada-123", "senha_nova": "nova-senha-2027", "confirmar_senha": "nova-senha-2027",
    })
    assert r.status_code == 403
    r = client.post(f"/api/medicos/{medico_id}/senha", json={
        "senha_atual": SENHA_NOVA, "senha_nova": "nova-senha-2027", "confirmar_senha": "nova-senha-2027",
    })
    assert r.status_code == 200


def test_api_remove_medico_e_some_da_lista(client, medicos):
    alvo = medicos[2].id
    r = client.delete(f"/api/medicos/{alvo}")
    assert r.status_code == 200
    assert r.get_json()["acao"] == "excluido"
    ids = [m["id"] for m in client.get("/api/medicos").get_json()]
    assert alvo not in ids
    assert client.delete(f"/api/medicos/{alvo}").status_code == 404


def test_api_arquivado_some_das_listas(client, medicos):
    alvo = medicos[3]
    db.session.add(Plantao(data=date.today() - timedelta(days=7), tipo="normal", horas=8,
                           medico_id=alvo.id, status="confirmado", origem="automatico"))
    db.session.commit()
    r = client.delete(f"/api/medicos/{alvo.id}")
    assert r.get_json()["acao"] == "arquivado"
    ids = [m["id"] for m in client.get("/api/medicos").get_json()]
    assert alvo.id not in ids
