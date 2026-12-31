"""Testes do gerenciamento de contas e casas pelo terminal (gerenciar_usuarios.py) e do seed."""
import os

import pytest
from sqlalchemy import select

import gerenciar_usuarios as gu
import seed
from app.extensions import db
from app.models import Casa, Foto, Usuario


@pytest.fixture
def no_app(app):
    with app.app_context():
        yield


@pytest.fixture
def cli(app, monkeypatch):
    """Faz os comandos (gerenciar_usuarios e seed) usarem o banco de teste, nunca o real."""
    monkeypatch.setattr(gu, "create_app", lambda: app)
    monkeypatch.setattr(seed, "create_app", lambda: app)
    return seed


def _conta(email, nome="Ana", senha="123456"):
    return gu.criar_usuario(email, nome, senha)


def _casa(usuario_id, nome="Casa", **extra):
    dados = dict(tipo="Casa", valor_aluguel=900, telefone_contato="11999999999", nome=nome)
    dados.update(extra)
    casa = Casa(proprietario_id=usuario_id, **dados)
    db.session.add(casa)
    db.session.commit()
    return casa.id


def _donos():
    return {c.id: c.proprietario_id for c in db.session.scalars(select(Casa)).all()}


def _existe_conta(email):
    return db.session.scalar(select(Usuario).where(Usuario.email == email)) is not None


def _foto_no_disco(app, nome_arquivo="foto_teste.jpg"):
    relativo = os.path.join("casas", nome_arquivo)
    caminho = os.path.join(app.config["PASTA_FOTOS"], relativo)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "wb") as arquivo:
        arquivo.write(b"fake-jpg")
    return relativo, caminho


# ---------- contas ----------

def test_criar_usuario_grava_senha_criptografada(no_app):
    usuario = gu.criar_usuario("Jack91@Gmail.com", "Jack", "12345678")
    assert usuario.email == "jack91@gmail.com"
    assert usuario.verificar_senha("12345678")
    assert usuario.senha_hash != "12345678"


def test_criar_usuario_nao_repete_email(no_app):
    gu.criar_usuario("jack91@gmail.com", "Jack", "12345678")
    with pytest.raises(gu.ErroUsuario, match="Já existe"):
        gu.criar_usuario("JACK91@gmail.com", "Outro", "abcdef")


def test_criar_usuario_recusa_senha_curta_e_email_invalido(no_app):
    with pytest.raises(gu.ErroUsuario, match="pelo menos 6"):
        gu.criar_usuario("a@teste.com", "Ana", "123")
    with pytest.raises(gu.ErroUsuario, match="E-mail inválido"):
        gu.criar_usuario("isso-nao-e-email", "Ana", "123456")


def test_trocar_senha(no_app):
    _conta("ana@teste.com")
    gu.trocar_senha("ana@teste.com", "nova1234")
    usuario = db.session.scalar(select(Usuario).where(Usuario.email == "ana@teste.com"))
    assert usuario.verificar_senha("nova1234")
    assert not usuario.verificar_senha("123456")


def test_remover_conta_sem_casas(no_app):
    _conta("ana@teste.com")
    assert gu.remover_usuario("ana@teste.com") == 0
    assert not _existe_conta("ana@teste.com")


def test_remover_conta_com_casas_sem_escolha_nao_apaga_nada(no_app):
    demo = _conta("demo@alugue.com")
    _casa(demo.id)
    _casa(demo.id)
    with pytest.raises(gu.ErroUsuario, match="tem 2 casa"):
        gu.remover_usuario("demo@alugue.com")
    assert _existe_conta("demo@alugue.com")
    assert len(db.session.scalars(select(Casa)).all()) == 2


def test_remover_transferindo_casas_mantem_todas(no_app):
    demo = _conta("demo@alugue.com")
    jack = _conta("jack91@gmail.com", "Jack", "12345678")
    ids = [_casa(demo.id, nome=f"Casa {i}") for i in range(3)]
    jack_id = jack.id

    total = gu.remover_usuario("demo@alugue.com", transferir_para="jack91@gmail.com")

    assert total == 3
    assert not _existe_conta("demo@alugue.com")
    assert _donos() == {i: jack_id for i in ids}


def test_transferir_mantem_as_fotos(app, no_app):
    demo = _conta("demo@alugue.com")
    _conta("jack91@gmail.com", "Jack", "12345678")
    casa_id = _casa(demo.id)
    relativo, caminho = _foto_no_disco(app)
    db.session.add(Foto(casa_id=casa_id, arquivo=relativo, ordem=0))
    db.session.commit()

    gu.remover_usuario("demo@alugue.com", transferir_para="jack91@gmail.com")

    assert os.path.exists(caminho)
    assert db.session.scalar(select(Foto).where(Foto.casa_id == casa_id)) is not None


def test_remover_apagando_casas_apaga_fotos_do_disco(app, no_app):
    demo = _conta("demo@alugue.com")
    casa_id = _casa(demo.id)
    relativo, caminho = _foto_no_disco(app)
    db.session.add(Foto(casa_id=casa_id, arquivo=relativo, ordem=0))
    db.session.commit()

    assert gu.remover_usuario("demo@alugue.com", apagar_casas_junto=True) == 1

    assert db.session.scalar(select(Casa)) is None
    assert not os.path.exists(caminho)


def test_remover_recusa_as_duas_opcoes_juntas(no_app):
    _conta("demo@alugue.com")
    _conta("jack91@gmail.com")
    with pytest.raises(gu.ErroUsuario, match="só uma opção"):
        gu.remover_usuario("demo@alugue.com", transferir_para="jack91@gmail.com", apagar_casas_junto=True)


def test_transferir_para_a_propria_conta_e_recusado(no_app):
    demo = _conta("demo@alugue.com")
    _casa(demo.id)
    with pytest.raises(gu.ErroUsuario, match="mesma"):
        gu.remover_usuario("demo@alugue.com", transferir_para="demo@alugue.com")
    assert len(db.session.scalars(select(Casa)).all()) == 1


def test_transferir_para_conta_inexistente_nao_muda_nada(no_app):
    demo = _conta("demo@alugue.com")
    casa_id = _casa(demo.id)
    with pytest.raises(gu.ErroUsuario, match="Não existe"):
        gu.remover_usuario("demo@alugue.com", transferir_para="ninguem@teste.com")
    assert _donos() == {casa_id: demo.id}


def test_remover_conta_inexistente_da_erro(no_app):
    with pytest.raises(gu.ErroUsuario, match="Não existe"):
        gu.remover_usuario("ninguem@teste.com")


# ---------- casas por id ----------

def test_listar_casas_da_conta(no_app):
    demo = _conta("demo@alugue.com")
    outro = _conta("outro@teste.com")
    a = _casa(demo.id, nome="Casa A")
    _casa(outro.id, nome="Casa de outro")
    ids = [c.id for c in gu.listar_casas("demo@alugue.com")]
    assert ids == [a]


def test_apagar_casas_so_as_da_propria_conta(no_app):
    demo = _conta("demo@alugue.com")
    jack = _conta("jack91@gmail.com")
    minha = _casa(demo.id)
    de_outro = _casa(jack.id)

    with pytest.raises(gu.ErroUsuario, match="não são da conta"):
        gu.apagar_casas("demo@alugue.com", [de_outro])
    assert len(db.session.scalars(select(Casa)).all()) == 2

    assert gu.apagar_casas("demo@alugue.com", [minha]) == 1
    assert list(_donos().keys()) == [de_outro]


def test_apagar_casas_com_id_inexistente_nao_apaga_nada(no_app):
    demo = _conta("demo@alugue.com")
    _casa(demo.id)
    with pytest.raises(gu.ErroUsuario, match="não encontrada"):
        gu.apagar_casas("demo@alugue.com", [999])
    assert len(db.session.scalars(select(Casa)).all()) == 1


# ---------- terminal ----------

def test_main_criar_e_listar(app, cli, capsys):
    assert gu.main(["criar", "--email", "jack91@gmail.com", "--nome", "Jack", "--senha", "12345678"]) == 0
    assert gu.main(["listar"]) == 0
    saida = capsys.readouterr().out
    assert "jack91@gmail.com" in saida
    assert "12345678" not in saida  # a senha nunca aparece na listagem


def test_main_remover_com_casas_sem_opcao_retorna_erro(app, cli, capsys):
    gu.main(["criar", "--email", "demo@alugue.com", "--nome", "Demo", "--senha", "123456"])
    cli.main(["--email", "demo@alugue.com"])
    capsys.readouterr()

    assert gu.main(["remover", "--email", "demo@alugue.com", "--sim"]) == 1
    assert "--transferir-casas-para" in capsys.readouterr().err
    with app.app_context():
        assert len(db.session.scalars(select(Casa)).all()) == len(seed.EXEMPLOS)


def test_main_remover_transferindo_casas(app, cli, capsys, monkeypatch):
    gu.main(["criar", "--email", "demo@alugue.com", "--nome", "Demo", "--senha", "123456"])
    cli.main(["--email", "demo@alugue.com"])
    gu.main(["criar", "--email", "jack91@gmail.com", "--nome", "Jack", "--senha", "12345678"])
    monkeypatch.setattr("builtins.input", lambda _: "SIM")
    capsys.readouterr()

    assert gu.main(["remover", "--email", "demo@alugue.com",
                    "--transferir-casas-para", "jack91@gmail.com"]) == 0

    assert "passaram para jack91@gmail.com" in capsys.readouterr().out
    with app.app_context():
        assert not _existe_conta("demo@alugue.com")
        assert len(db.session.scalars(select(Casa)).all()) == len(seed.EXEMPLOS)


def test_main_remover_cancelado_nao_apaga(app, cli, capsys, monkeypatch):
    gu.main(["criar", "--email", "demo@alugue.com", "--nome", "Demo", "--senha", "123456"])
    cli.main(["--email", "demo@alugue.com"])
    monkeypatch.setattr("builtins.input", lambda _: "")  # Enter não é SIM
    capsys.readouterr()

    assert gu.main(["remover", "--email", "demo@alugue.com", "--apagar-casas"]) == 0

    assert "Cancelado" in capsys.readouterr().out
    with app.app_context():
        assert _existe_conta("demo@alugue.com")
        assert len(db.session.scalars(select(Casa)).all()) == len(seed.EXEMPLOS)


def test_main_listar_casas_mostra_ids(app, cli, capsys):
    gu.main(["criar", "--email", "jack91@gmail.com", "--nome", "Jack", "--senha", "12345678"])
    cli.main(["--email", "jack91@gmail.com"])
    capsys.readouterr()
    assert gu.main(["listar-casas", "--email", "jack91@gmail.com"]) == 0
    saida = capsys.readouterr().out
    assert "Casa dos Girassóis" in saida
    assert "R$ 1.800" in saida


def test_main_apagar_casas_por_id(app, cli, capsys, monkeypatch):
    gu.main(["criar", "--email", "jack91@gmail.com", "--nome", "Jack", "--senha", "12345678"])
    cli.main(["--email", "jack91@gmail.com"])
    with app.app_context():
        ids = [c.id for c in gu.listar_casas("jack91@gmail.com")]
    monkeypatch.setattr("builtins.input", lambda _: "SIM")
    capsys.readouterr()

    assert gu.main(["apagar-casas", "--email", "jack91@gmail.com", "--ids", str(ids[0])]) == 0

    assert "1 casa(s) apagada(s)" in capsys.readouterr().out
    with app.app_context():
        assert len(db.session.scalars(select(Casa)).all()) == len(seed.EXEMPLOS) - 1


# ---------- seed ----------

def test_seed_exige_conta_existente(app, cli, capsys):
    assert cli.main(["--email", "ninguem@teste.com"]) == 1
    assert "não existe conta" in capsys.readouterr().err


def test_seed_cria_casas_para_a_conta(app, cli, capsys):
    gu.main(["criar", "--email", "jack91@gmail.com", "--nome", "Jack", "--senha", "12345678"])
    assert cli.main(["--email", "jack91@gmail.com"]) == 0
    with app.app_context():
        assert len(db.session.scalars(select(Casa)).all()) == len(seed.EXEMPLOS)
    # rodar de novo não duplica
    assert cli.main(["--email", "jack91@gmail.com"]) == 0
    with app.app_context():
        assert len(db.session.scalars(select(Casa)).all()) == len(seed.EXEMPLOS)
