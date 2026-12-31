"""Testes da lista de alimentos in natura: cadastro completo e identificadores únicos."""
from app.alimentos_naturais import ALIMENTOS_NATURAIS, CATEGORIAS


def test_cada_item_tem_consulta_foto_e_emoji():
    for alimento in ALIMENTOS_NATURAIS:
        assert alimento["consulta"].strip(), alimento["nome"]
        assert alimento["foto_busca"].strip(), alimento["nome"]
        assert alimento["emoji"].strip(), alimento["nome"]
        assert alimento["termos"], alimento["nome"]


def test_identificadores_sao_unicos():
    slugs = [alimento["slug"] for alimento in ALIMENTOS_NATURAIS]
    assert len(slugs) == len(set(slugs))


def test_lista_cobre_as_categorias_e_tem_bastante_coisa():
    categorias_usadas = {alimento["categoria"] for alimento in ALIMENTOS_NATURAIS}

    assert categorias_usadas == set(CATEGORIAS)
    assert len(ALIMENTOS_NATURAIS) >= 80
