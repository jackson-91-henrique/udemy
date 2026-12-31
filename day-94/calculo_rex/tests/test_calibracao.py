"""Testes da calibração: os pixels da tela acham o dinossauro, mesmo com cliques imprecisos."""
import pytest

import app.bot.calibracao as calibracao_mod
import app.bot.referencia as referencia_mod
from app.bot.calibracao import (
    calibrar_na_tela, carregar_calibracao, deslocar_calibracao, invalidar_calibracao,
    localizar_dinossauro, montar_calibracao, recalibrar_para_janela, salvar_calibracao, validar_calibracao,
)
from tests.tela_falsa import captura_de, criar_tela

OX, OY, E = 100.0, 50.0, 2.0


@pytest.fixture
def tela(monkeypatch):
    imagem = criar_tela(OX, OY, E)
    monkeypatch.setattr(calibracao_mod, "capturar", captura_de(imagem))
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(imagem))
    return imagem


def _cliques(erro=0):
    """Cliques no dinossauro, com erro em pixels (pode ser negativo)."""
    return {
        "topo": {"x": round(OX + 85 * E), "y": round(OY + 93 * E) + erro},
        "pe": {"x": round(OX + 70 * E), "y": round(OY + 140 * E) - erro},
        "frente": {"x": round(OX + 94 * E), "y": round(OY + 100 * E)},
    }


def test_localiza_topo_base_e_frente_na_tela_sintetica():
    imagem = criar_tela(OX, OY, E).convert("L")
    topo, base, frente = localizar_dinossauro(imagem, OX, OY, E)
    assert topo == pytest.approx(OY + 93 * E, abs=2)
    assert base == pytest.approx(OY + 140 * E, abs=2)
    assert frente == pytest.approx(OX + 94 * E, abs=2)


@pytest.mark.parametrize("erro", [0, 5, -5, 8])
def test_calibracao_acha_a_escala_mesmo_com_cliques_imprecisos(tela, app_teste, erro):
    cal = calibrar_na_tela(_cliques(erro), {"x": 300, "y": 300}, {"w": 900, "h": 500})
    assert cal["escala"] == pytest.approx(E, rel=0.02)
    assert cal["x"] == pytest.approx(OX, abs=3)
    assert cal["y"] == pytest.approx(OY, abs=3)


def test_calibracao_guarda_origem_tamanho_e_referencia(tela, app_teste):
    calibrar_na_tela(_cliques(), {"x": 300, "y": 300}, {"w": 900, "h": 500})
    cal = carregar_calibracao()
    assert cal["origem"] == {"x": 300, "y": 300}
    assert cal["tamanho"] == {"w": 900, "h": 500}
    assert referencia_mod.REFERENCIA_PATH.exists()


def test_recusa_clique_longe_do_dinossauro(monkeypatch, app_teste):
    vazia = criar_tela(0, 0, 1, largura=900, altura=500)
    vazia.paste(247, (0, 0, 900, 500))  # tela sem nada
    monkeypatch.setattr(calibracao_mod, "capturar", captura_de(vazia))
    with pytest.raises(ValueError, match="Não encontrei o dinossauro"):
        calibrar_na_tela(_cliques(), {"x": 0, "y": 0}, {"w": 900, "h": 500})


def test_recusa_cliques_trocados(app_teste):
    with pytest.raises(ValueError):
        calibrar_na_tela({"topo": {"x": 1, "y": 300}, "pe": {"x": 1, "y": 100}, "frente": {"x": 5, "y": 200}},
                         {"x": 0, "y": 0}, {"w": 900, "h": 500})


def test_montar_recusa_escala_absurda():
    with pytest.raises(ValueError, match="fora do esperado"):
        montar_calibracao(100, 135, 300, {"x": 0, "y": 0}, {"w": 900, "h": 500})


def test_validacao_exige_origem_e_tamanho():
    base = {"x": 10, "y": 20, "largura": 600, "altura": 150}
    with pytest.raises(ValueError):
        validar_calibracao(base)
    completo = {**base, "origem": {"x": 1, "y": 2}, "tamanho": {"w": 900, "h": 500}}
    assert validar_calibracao(completo)["tamanho"] == {"w": 900, "h": 500}


def test_deslocar_calibracao_salva_a_correcao(app_teste):
    cal = montar_calibracao(300, 400, 500, {"x": 1, "y": 2}, {"w": 900, "h": 500})
    salvar_calibracao(cal)
    corrigida = deslocar_calibracao(cal, 3, -2)
    assert corrigida["x"] == cal["x"] + 3
    assert carregar_calibracao()["y"] == cal["y"] - 2


def test_invalidar_apaga_calibracao_e_referencia(tela, app_teste):
    calibrar_na_tela(_cliques(), {"x": 300, "y": 300}, {"w": 900, "h": 500})
    assert carregar_calibracao() is not None
    invalidar_calibracao()
    assert carregar_calibracao() is None
    assert not referencia_mod.REFERENCIA_PATH.exists()


def test_recalibrar_acha_o_dinossauro_quando_o_jogo_muda_de_tamanho(monkeypatch, app_teste):
    # Calibração feita a escala 2 na janela 900x500. A janela passa a 675x375 (zoom de 75%):
    # o jogo também encolhe, e a escala vira 1,5. O bot deve achar isso sem cliques.
    monkeypatch.setattr(calibracao_mod, "capturar", captura_de(criar_tela(OX, OY, E)))
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(criar_tela(OX, OY, E)))
    antiga = calibrar_na_tela(_cliques(), {"x": 300, "y": 300}, {"w": 900, "h": 500})

    k = 0.75
    janela = {"x": 300, "y": 300, "w": 675, "h": 375}
    ox_novo = janela["x"] + (antiga["x"] - 300) * k
    oy_novo = janela["y"] + (antiga["y"] - 300) * k
    tela_nova = criar_tela(ox_novo, oy_novo, E * k, largura=1200, altura=800)
    monkeypatch.setattr(calibracao_mod, "capturar", captura_de(tela_nova))
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(tela_nova))

    nova = recalibrar_para_janela(antiga, janela)
    assert nova is not None
    assert nova["escala"] == pytest.approx(E * k, rel=0.03)
    assert nova["x"] == pytest.approx(ox_novo, abs=3)
    assert nova["tamanho"] == {"w": 675, "h": 375}
    assert carregar_calibracao()["escala"] == pytest.approx(E * k, rel=0.03)


def test_recalibrar_sem_dinossauro_devolve_none(monkeypatch, app_teste):
    monkeypatch.setattr(calibracao_mod, "capturar", captura_de(criar_tela(OX, OY, E)))
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(criar_tela(OX, OY, E)))
    antiga = calibrar_na_tela(_cliques(), {"x": 300, "y": 300}, {"w": 900, "h": 500})
    vazia = criar_tela(0, 0, 1, largura=900, altura=500)
    vazia.paste(247, (0, 0, 900, 500))
    monkeypatch.setattr(calibracao_mod, "capturar", captura_de(vazia))
    assert recalibrar_para_janela(antiga, {"x": 300, "y": 300, "w": 675, "h": 375}) is None
