"""Verificação do fuso: o verificar_configuracao.py aponta a falta do tzdata antes de o site iniciar."""
from zoneinfo import ZoneInfoNotFoundError

from app import diagnostico
from app.diagnostico import ERRO, OK, diagnosticar_fuso, tem_erro


def test_fuso_de_brasilia_esta_disponivel():
    achado = diagnosticar_fuso("America/Sao_Paulo")
    assert achado.nivel == OK
    assert not tem_erro([achado])


def test_fuso_inexistente_indica_o_comando_de_instalacao():
    achado = diagnosticar_fuso("Nao/Existe")
    assert achado.nivel == ERRO
    assert "tzdata" in achado.detalhe
    assert "python -m pip install -r requirements.txt" in achado.detalhe


def test_sem_base_de_fusos_o_erro_aparece_mesmo_com_nome_certo(monkeypatch):
    def sem_base(_nome):
        raise ZoneInfoNotFoundError("No time zone found with key America/Sao_Paulo")

    monkeypatch.setattr(diagnostico, "ZoneInfo", sem_base)
    achado = diagnosticar_fuso("America/Sao_Paulo")
    assert achado.nivel == ERRO
    assert "python -m pip install -r requirements.txt" in achado.detalhe
