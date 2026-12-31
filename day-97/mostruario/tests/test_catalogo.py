"""Cadastro das fotos reais (gerenciar_catalogo.py)."""
import pytest
from sqlalchemy import select

from app.catalogo import adicionar_foto, preco_para_centavos, slugify
from app.extensions import db
from app.models import Photo, Place


def _imagem(tmp_path, nome="foto.jpg"):
    arquivo = tmp_path / nome
    arquivo.write_bytes(b"\xff\xd8\xff\xe0 imagem de teste")
    return arquivo


def test_slugify_remove_acentos_e_espacos():
    assert slugify("Vale do Pati ao amanhecer") == "vale-do-pati-ao-amanhecer"
    assert slugify("Lençóis Maranhenses") == "lencois-maranhenses"


def test_slugify_recusa_texto_sem_letras():
    with pytest.raises(ValueError):
        slugify("!!!")


@pytest.mark.parametrize(
    "texto, centavos",
    [("89,90", 8990), ("89.90", 8990), ("89", 8900), ("R$ 1.299,90", 129990), (" 7,5 ", 750)],
)
def test_preco_aceita_formatos_brasileiros(texto, centavos):
    assert preco_para_centavos(texto) == centavos


@pytest.mark.parametrize("texto", ["abc", "", "0", "-5"])
def test_preco_invalido_e_recusado(texto):
    with pytest.raises(ValueError):
        preco_para_centavos(texto)


def test_adiciona_foto_copia_a_imagem_e_cria_o_lugar(app, tmp_path):
    pasta = tmp_path / "fotos"
    with app.app_context():
        foto = adicionar_foto(
            titulo="Foto Nova Teste",
            lugar_nome="Lugar Novo",
            estado="Minas Gerais",
            preco_texto="79,90",
            arquivo_origem=_imagem(tmp_path),
            destaque=True,
            pasta_destino=pasta,
        )
        assert foto.slug == "foto-nova-teste"
        assert foto.image == "fotos/foto-nova-teste.jpg"
        assert foto.price_cents == 7990
        assert foto.featured is True
        assert (pasta / "foto-nova-teste.jpg").is_file()
        assert db.session.scalar(select(Place).where(Place.name == "Lugar Novo")) is not None


def test_titulo_repetido_ganha_sufixo_e_reaproveita_o_lugar(app, tmp_path):
    pasta = tmp_path / "fotos"
    with app.app_context():
        primeira = adicionar_foto("Foto Repetida", "Serra Teste", "MG", "10", _imagem(tmp_path, "a.jpg"), pasta_destino=pasta)
        segunda = adicionar_foto("Foto Repetida", "Serra Teste", "MG", "12", _imagem(tmp_path, "b.jpg"), pasta_destino=pasta)
        assert primeira.slug == "foto-repetida"
        assert segunda.slug == "foto-repetida-2"
        assert segunda.place_id == primeira.place_id
        assert db.session.scalar(select(Place.id).where(Place.name == "Serra Teste")) is not None


def test_formato_nao_aceito_e_recusado(app, tmp_path):
    with app.app_context():
        with pytest.raises(ValueError, match="não aceito"):
            adicionar_foto("Foto", "Lugar", "UF", "10", _imagem(tmp_path, "foto.gif"), pasta_destino=tmp_path)


def test_arquivo_inexistente_e_recusado(app, tmp_path):
    with app.app_context():
        with pytest.raises(FileNotFoundError):
            adicionar_foto("Foto", "Lugar", "UF", "10", tmp_path / "nao-existe.jpg", pasta_destino=tmp_path)


def test_sem_preco_valido_nao_grava_nada(app, tmp_path):
    with app.app_context():
        antes = db.session.scalar(select(Photo.id).order_by(Photo.id.desc()).limit(1))
        with pytest.raises(ValueError):
            adicionar_foto("Foto Sem Preco", "Lugar", "UF", "zero", _imagem(tmp_path), pasta_destino=tmp_path)
        depois = db.session.scalar(select(Photo.id).order_by(Photo.id.desc()).limit(1))
        assert antes == depois
