"""Anunciar, editar, marcar como alugada, fotos, favoritos e remover anúncios."""
import io
import os

from sqlalchemy import select

from app.extensions import db
from app.models import Casa, Favorito, Foto
from tests.conftest import imagem_png


def dados_casa(**extra):
    base = {
        "nome": "Casa Azul",
        "localizacao": "Rua A, 10",
        "bairro": "Centro",
        "tipo": "Casa",
        "descricao": "Casa ótima e arejada",
        "valor_aluguel": "1500",
        "telefone_contato": "(31) 99999-0000",
        "quartos": "2",
        "banheiros": "1",
        "vagas": "1",
        "area_m2": "80",
        "tem_garagem": "sim",
        "agua_separada": "sim",
        "luz_separada": "nao",
        "portao": "sim",
        "lote": "independente",
        "mobiliada": "",
        "aceita_pets": "sim",
        "status": "disponivel",
    }
    base.update(extra)
    return base


def test_criar_casa_exige_login(client):
    assert client.get("/painel/casas/nova").status_code == 302
    assert client.post("/painel/casas/nova", data=dados_casa()).status_code == 302


def test_criar_casa_so_com_nome(client, usuario_logado, app):
    resposta = client.post("/painel/casas/nova", data=dados_casa(localizacao=""))
    assert resposta.status_code == 302
    with app.app_context():
        casa = db.session.scalar(select(Casa))
        assert casa.nome == "Casa Azul"
        assert casa.localizacao is None


def test_criar_casa_so_com_localizacao(client, usuario_logado, app):
    resposta = client.post("/painel/casas/nova", data=dados_casa(nome="", localizacao="Av. Brasil, 500"))
    assert resposta.status_code == 302
    with app.app_context():
        casa = db.session.scalar(select(Casa))
        assert casa.nome is None
        assert casa.titulo == "Av. Brasil, 500"


def test_criar_casa_exige_nome_ou_localizacao(client, usuario_logado):
    resposta = client.post("/painel/casas/nova", data=dados_casa(nome="", localizacao=""))
    assert resposta.status_code == 200
    assert "Informe o nome do lugar".encode() in resposta.data


def test_telefone_precisa_ter_ddd(client, usuario_logado):
    resposta = client.post("/painel/casas/nova", data=dados_casa(telefone_contato="99999"))
    assert resposta.status_code == 200
    assert "DDD".encode() in resposta.data


def test_salva_telefone_so_com_digitos_e_respostas_sim_nao(client, usuario_logado, app):
    client.post("/painel/casas/nova", data=dados_casa(mobiliada="", luz_separada="nao"))
    with app.app_context():
        casa = db.session.scalar(select(Casa))
        assert casa.telefone_contato == "31999990000"
        assert casa.tem_garagem is True
        assert casa.agua_separada is True
        assert casa.luz_separada is False
        assert casa.mobiliada is None  # "Não informar" vira None, não False
        assert casa.lote == "independente"


def test_editar_atualiza_dados(client, usuario_logado, app, cadastrar_casa):
    minha_casa = cadastrar_casa(usuario_logado, nome="Minha casa")
    resposta = client.post(f"/painel/casas/{minha_casa}/editar", data=dados_casa(nome="Casa Verde", valor_aluguel="1700"))
    assert resposta.status_code == 302
    with app.app_context():
        casa = db.session.get(Casa, minha_casa)
        assert casa.nome == "Casa Verde"
        assert casa.valor_aluguel == 1700


def test_outro_usuario_nao_edita_nem_remove(client, criar_usuario, cadastrar_casa, contar_casas):
    dono = criar_usuario(nome="Dono", email="dono@teste.com")
    casa_do_dono = cadastrar_casa(dono, nome="Casa do dono")
    criar_usuario(nome="Intruso", email="intruso@teste.com")
    client.post("/entrar", data={"email": "intruso@teste.com", "senha": "123456"})
    assert client.get(f"/painel/casas/{casa_do_dono}/editar").status_code == 403
    assert client.post(f"/painel/casas/{casa_do_dono}/remover").status_code == 403
    assert client.post(f"/painel/casas/{casa_do_dono}/status", data={"status": "alugada"}).status_code == 403
    assert contar_casas() == 1  # o anúncio continua lá


def test_marcar_como_alugada_e_voltar(client, usuario_logado, app, cadastrar_casa):
    casa_id = cadastrar_casa(usuario_logado)
    client.post(f"/painel/casas/{casa_id}/status", data={"status": "alugada"})
    with app.app_context():
        assert db.session.get(Casa, casa_id).status == "alugada"
    client.post(f"/painel/casas/{casa_id}/status", data={"status": "disponivel"})
    with app.app_context():
        assert db.session.get(Casa, casa_id).status == "disponivel"


def test_status_invalido_retorna_erro(client, usuario_logado, cadastrar_casa):
    casa_id = cadastrar_casa(usuario_logado)
    assert client.post(f"/painel/casas/{casa_id}/status", data={"status": "qualquer"}).status_code == 400


def test_upload_de_fotos_e_remocao(client, usuario_logado, app, cadastrar_casa):
    casa_id = cadastrar_casa(usuario_logado)
    resposta = client.post(
        f"/painel/casas/{casa_id}/editar",
        data={**dados_casa(), "fotos": [(imagem_png(), "frente.png"), (imagem_png(), "fundo.png")]},
    )
    assert resposta.status_code == 302
    with app.app_context():
        fotos = db.session.scalars(select(Foto).where(Foto.casa_id == casa_id).order_by(Foto.ordem)).all()
        assert len(fotos) == 2
        caminho = os.path.join(app.config["PASTA_FOTOS"], fotos[0].arquivo)
        assert os.path.exists(caminho)
        id_remover = fotos[0].id
        arquivo_removido = os.path.join(app.config["PASTA_FOTOS"], fotos[0].arquivo)

    # Remove a primeira foto
    client.post(
        f"/painel/casas/{casa_id}/editar",
        data={**dados_casa(), "remover_fotos": [str(id_remover)]},
    )
    with app.app_context():
        restantes = db.session.scalars(select(Foto).where(Foto.casa_id == casa_id)).all()
        assert len(restantes) == 1
        assert not os.path.exists(arquivo_removido)


def test_definir_capa_troca_a_primeira_foto(client, usuario_logado, app, cadastrar_casa):
    casa_id = cadastrar_casa(usuario_logado)
    client.post(
        f"/painel/casas/{casa_id}/editar",
        data={**dados_casa(), "fotos": [(imagem_png(), "a.png"), (imagem_png(), "b.png")]},
    )
    with app.app_context():
        fotos = db.session.scalars(select(Foto).where(Foto.casa_id == casa_id).order_by(Foto.ordem)).all()
        primeira, segunda = fotos[0].id, fotos[1].id
    client.post(f"/painel/casas/{casa_id}/fotos/{segunda}/capa")
    with app.app_context():
        capa = db.session.scalar(select(Casa).where(Casa.id == casa_id)).capa
        assert capa.id == segunda
        assert capa.id != primeira


def test_arquivo_que_nao_e_imagem_e_recusado(client, usuario_logado, app):
    resposta = client.post(
        "/painel/casas/nova",
        data={**dados_casa(), "fotos": [(io.BytesIO(b"isto nao e uma imagem"), "foto.png")]},
    )
    assert resposta.status_code == 200
    assert "Não consegui ler a imagem".encode() in resposta.data
    with app.app_context():
        assert db.session.scalar(select(Casa)) is None


def test_extensao_nao_permitida_e_recusada(client, usuario_logado):
    resposta = client.post(
        "/painel/casas/nova",
        data={**dados_casa(), "fotos": [(imagem_png(), "virus.exe")]},
    )
    assert resposta.status_code == 200
    assert "não é uma imagem aceita".encode() in resposta.data


def test_remover_anuncio_apaga_casa_e_favoritos(client, usuario_logado, app, cadastrar_casa, contar_casas):
    casa_id = cadastrar_casa(usuario_logado)
    client.post(f"/casas/{casa_id}/favoritar")
    resposta = client.post(f"/painel/casas/{casa_id}/remover")
    assert resposta.status_code == 302
    assert contar_casas() == 0
    with app.app_context():
        assert db.session.scalar(select(Favorito)) is None


def test_visualizacoes_nao_contam_o_proprio_dono(client, usuario_logado, app, cadastrar_casa):
    casa_id = cadastrar_casa(usuario_logado)
    client.get(f"/casas/{casa_id}")
    with app.app_context():
        assert db.session.get(Casa, casa_id).visualizacoes == 0
    client.post("/sair")
    client.get(f"/casas/{casa_id}")
    with app.app_context():
        assert db.session.get(Casa, casa_id).visualizacoes == 1


def test_favoritar_exige_login_e_alterna(client, usuario_logado, app, cadastrar_casa, criar_usuario):
    outro = criar_usuario(nome="Outro", email="outro@teste.com")
    casa_id = cadastrar_casa(outro)  # anúncio de outra pessoa
    client.post(f"/casas/{casa_id}/favoritar")
    client.post(f"/casas/{casa_id}/favoritar")
    with app.app_context():
        assert db.session.scalar(select(Favorito)) is None  # marcou e desmarcou
    client.post("/sair")
    assert client.post(f"/casas/{casa_id}/favoritar").status_code == 302


def test_perfil_aceita_foto_opcional(client, usuario_logado, app):
    resposta = client.post("/painel/perfil", data={"nome": "Ana Maria", "telefone": "(31) 98888-7777"})
    assert resposta.status_code == 302
    resposta = client.post(
        "/painel/perfil",
        data={"nome": "Ana Maria", "telefone": "", "foto_perfil": (imagem_png((300, 300)), "eu.png")},
    )
    assert resposta.status_code == 302
    from app.models import Usuario
    with app.app_context():
        usuario = db.session.get(Usuario, usuario_logado)
        assert usuario.nome == "Ana Maria"
        assert usuario.foto_perfil.startswith("perfis/")
