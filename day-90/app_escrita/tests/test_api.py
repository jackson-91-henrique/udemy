"""Testes da camada api: rascunhos e inspirações."""

from datetime import datetime

import pytest

from api import inspiracoes, rascunhos


def test_salvar_cria_arquivo_utf8(tmp_path):
    arquivo = rascunhos.salvar_rascunho(
        "Olá, mundo: ação!",
        pasta=tmp_path,
        agora=datetime(2026, 12, 27, 18, 49, 5),
    )
    assert arquivo.name == "rascunho_20261227_184905.txt"
    assert arquivo.read_text(encoding="utf-8") == "Olá, mundo: ação!"


def test_salvar_no_mesmo_segundo_nao_sobrescreve(tmp_path):
    momento = datetime(2026, 1, 1, 10, 0, 0)
    primeiro = rascunhos.salvar_rascunho("um", pasta=tmp_path, agora=momento)
    segundo = rascunhos.salvar_rascunho("dois", pasta=tmp_path, agora=momento)
    assert primeiro != segundo
    assert primeiro.read_text(encoding="utf-8") == "um"
    assert len(rascunhos.listar_rascunhos(tmp_path)) == 2


def test_texto_vazio_nao_e_salvo(tmp_path):
    with pytest.raises(ValueError):
        rascunhos.salvar_rascunho("   ", pasta=tmp_path)
    assert rascunhos.listar_rascunhos(tmp_path) == []


def test_inspiracao_nao_repete_a_anterior(tmp_path):
    arquivo = tmp_path / "inspiracoes.json"
    arquivo.write_text('{"inspiracoes": ["A", "B"]}', encoding="utf-8")
    for _ in range(20):
        assert inspiracoes.obter_inspiracao(anterior="A", arquivo=arquivo) == "B"


def test_arquivo_real_de_inspiracoes_tem_frases():
    frases = inspiracoes.carregar_inspiracoes()
    assert len(frases) >= 5
    assert all(frase.strip() for frase in frases)
