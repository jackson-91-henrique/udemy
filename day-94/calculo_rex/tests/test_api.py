"""Testes das páginas e da API: fluxo completo com uma tela falsa (sem jogo de verdade)."""

import pytest

import app.api.routes as routes
import app.bot.calibracao as calibracao_mod
import app.bot.referencia as referencia_mod
import app.bot.previa as previa_mod
from app.bot.controlador import ControladorBot
from tests.tela_falsa import captura_de, criar_tela

OX, OY, E = 100.0, 50.0, 2.0
ORIGEM = {"x": 300, "y": 300}
TAMANHO = {"w": 900, "h": 500}


def _cliques():
    return {
        "topo": {"x": round(OX + 85 * E), "y": round(OY + 93 * E)},
        "pe": {"x": round(OX + 70 * E), "y": round(OY + 140 * E)},
        "frente": {"x": round(OX + 94 * E), "y": round(OY + 100 * E)},
    }


@pytest.fixture
def tela(monkeypatch):
    imagem = criar_tela(OX, OY, E)
    for modulo in (calibracao_mod, referencia_mod, previa_mod):
        monkeypatch.setattr(modulo, "capturar", captura_de(imagem))
    return imagem


@pytest.fixture
def bot_falso(monkeypatch):
    """Não inicia o bot de verdade: só registra que ele seria ligado."""
    chamadas = []

    def iniciar(self, obter, contagem, ao_terminar, obter_foco=None):
        chamadas.append(obter)
        return True

    monkeypatch.setattr(ControladorBot, "iniciar", iniciar)
    return chamadas


def _heartbeat(cliente, **mudancas):
    base = {"x": ORIGEM["x"], "y": ORIGEM["y"], "w": TAMANHO["w"], "h": TAMANHO["h"], "visivel": "1"}
    base.update(mudancas)
    return cliente.get("/api/status", query_string=base).get_json()


def _calibrar(cliente):
    _heartbeat(cliente)
    resposta = cliente.post("/api/calibracao", json={**_cliques(), "origem": ORIGEM, "tamanho": TAMANHO})
    assert resposta.status_code == 200, resposta.get_json()
    return resposta.get_json()["calibracao"]


def test_status_inicial(cliente):
    dados = cliente.get("/api/status").get_json()
    assert dados["bot"]["ativo"] is False
    assert dados["calibracao"] is None
    assert dados["janela"]["estado"] == "sem_calibracao"


def test_calibracao_com_cliques_salva_e_le(cliente, tela):
    cal = _calibrar(cliente)
    assert cal["origem"] == ORIGEM
    assert cal["tamanho"] == TAMANHO
    assert cliente.get("/api/calibracao").get_json()["calibracao"] == cal


def test_calibracao_sem_cliques_retorna_400(cliente):
    assert cliente.post("/api/calibracao", json={}).status_code == 400


def test_calibracao_com_corpo_invalido_retorna_400(cliente):
    assert cliente.post("/api/calibracao", json=[1, 2]).status_code == 400


def test_calibracao_sem_tamanho_do_jogo_retorna_400(cliente, tela):
    resposta = cliente.post("/api/calibracao", json={**_cliques(), "origem": ORIGEM})
    assert resposta.status_code == 400


def test_iniciar_sem_calibracao_retorna_400(cliente):
    resposta = cliente.post("/api/bot/iniciar")
    assert resposta.status_code == 400
    assert "Calibre" in resposta.get_json()["erro"]


def test_iniciar_sem_a_pagina_informar_a_janela_retorna_409(cliente, tela, app_teste):
    _calibrar(cliente)
    app_teste.extensions["bot"].atualizar_janela(None)  # a página parou de informar a posição
    resposta = cliente.post("/api/bot/iniciar")
    assert resposta.status_code == 409


def test_iniciar_com_tudo_certo_liga_o_bot(cliente, tela, bot_falso):
    _calibrar(cliente)
    _heartbeat(cliente)
    resposta = cliente.post("/api/bot/iniciar")
    assert resposta.status_code == 202
    assert len(bot_falso) == 1


def test_tamanho_diferente_se_ajusta_sozinho_sem_pedir_calibracao(cliente, tela, bot_falso):
    # Zoom ou janela redimensionada: o jogo muda de escala e o bot se recalibra sozinho
    _calibrar(cliente)
    _heartbeat(cliente, w=1200)
    resposta = cliente.post("/api/bot/iniciar")
    assert resposta.status_code == 202
    calibracao = cliente.get("/api/calibracao").get_json()["calibracao"]
    assert calibracao is not None
    assert calibracao["tamanho"] == {"w": 1200, "h": 500}


def test_tamanho_diferente_sem_dinossauro_pede_calibracao_sem_apagar(cliente, tela, bot_falso, monkeypatch):
    # Se o dinossauro não é achado no tamanho novo, o bot pede calibração, mas não apaga a que existe
    _calibrar(cliente)
    vazia = criar_tela(0, 0, 1, largura=1200, altura=500)
    vazia.paste(247, (0, 0, 1200, 500))
    monkeypatch.setattr(calibracao_mod, "capturar", captura_de(vazia))
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(vazia))
    _heartbeat(cliente, w=1200)
    resposta = cliente.post("/api/bot/iniciar")
    assert resposta.status_code == 409
    assert "tamanho" in resposta.get_json()["erro"].lower()
    assert cliente.get("/api/calibracao").get_json()["calibracao"] is not None


def test_referencia_que_nao_confere_e_nao_se_ajusta_pede_calibracao_sem_apagar(cliente, tela, bot_falso, monkeypatch):
    # Layout que mudou de verdade e não se ajusta: o bot não liga, pede calibração e mantém a antiga
    _calibrar(cliente)
    monkeypatch.setattr(routes, "alinhar_referencia", lambda area: {"ok": False, "dx": 0, "dy": 0, "diferenca": 0.5})
    monkeypatch.setattr(routes, "recalibrar_para_janela", lambda cal, janela: None)
    _heartbeat(cliente)
    resposta = cliente.post("/api/bot/iniciar")
    assert resposta.status_code == 409
    assert "calibre de novo" in resposta.get_json()["erro"]
    assert cliente.get("/api/calibracao").get_json()["calibracao"] is not None
    assert bot_falso == []


def test_nova_calibracao_substitui_a_antiga(cliente, tela):
    # O arquivo é um só: calibrar de novo troca a calibração salva pela nova
    _calibrar(cliente)
    _heartbeat(cliente, w=1000)
    nova = cliente.post("/api/calibracao", json={**_cliques(), "origem": ORIGEM, "tamanho": {"w": 1000, "h": 500}})
    assert nova.status_code == 200
    salva = cliente.get("/api/calibracao").get_json()["calibracao"]
    assert salva["tamanho"] == {"w": 1000, "h": 500}


def test_sem_foco_nao_liga_o_bot_e_nao_apaga_a_calibracao(cliente, tela, bot_falso):
    _calibrar(cliente)
    _heartbeat(cliente, foco="0")
    resposta = cliente.post("/api/bot/iniciar")
    assert resposta.status_code == 409
    assert "primeiro plano" in resposta.get_json()["erro"]
    assert cliente.get("/api/calibracao").get_json()["calibracao"] is not None


def test_jogo_fora_da_tela_bloqueia_sem_apagar(cliente, tela, bot_falso):
    _calibrar(cliente)
    _heartbeat(cliente, visivel="0")
    resposta = cliente.post("/api/bot/iniciar")
    assert resposta.status_code == 409
    assert cliente.get("/api/calibracao").get_json()["calibracao"] is not None


def test_layout_que_nao_confere_se_ajusta_quando_o_dinossauro_continua_na_tela(cliente, tela, bot_falso, monkeypatch):
    # Conteúdo rolado por dentro do jogo: o dinossauro continua lá, então o bot acha de novo
    _calibrar(cliente)
    trocada = criar_tela(OX, OY, E, deslocamento_y=60)
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(trocada))
    monkeypatch.setattr(calibracao_mod, "capturar", captura_de(trocada))
    _heartbeat(cliente)
    resposta = cliente.post("/api/bot/iniciar")
    assert resposta.status_code == 202


def test_tela_sem_dinossauro_bloqueia_o_inicio_sem_apagar_a_calibracao(cliente, tela, bot_falso, monkeypatch):
    # Tela em branco: não dá para conferir agora. O bot não começa, mas a calibração fica salva.
    _calibrar(cliente)
    vazia = criar_tela(0, 0, 1, largura=900, altura=500)
    vazia.paste(247, (0, 0, 900, 500))
    monkeypatch.setattr(referencia_mod, "capturar", captura_de(vazia))
    monkeypatch.setattr(calibracao_mod, "capturar", captura_de(vazia))
    _heartbeat(cliente)
    resposta = cliente.post("/api/bot/iniciar")
    assert resposta.status_code == 409
    assert cliente.get("/api/calibracao").get_json()["calibracao"] is not None


def test_pagina_rolada_nao_precisa_recalibrar(cliente, tela, bot_falso, monkeypatch):
    _calibrar(cliente)
    # A página rolou: o jogo (e o dinossauro) mudou de lugar na tela, junto com a janela
    deslocada = criar_tela(OX + 15, OY - 80, E)
    for modulo in (calibracao_mod, referencia_mod, previa_mod):
        monkeypatch.setattr(modulo, "capturar", captura_de(deslocada))
    _heartbeat(cliente, x=ORIGEM["x"] + 15, y=ORIGEM["y"] - 80)
    resposta = cliente.post("/api/bot/iniciar")
    assert resposta.status_code == 202
    assert cliente.get("/api/calibracao").get_json()["calibracao"] is not None


def test_comecar_jogo_aperta_espaco(cliente, monkeypatch):
    chamadas = []
    monkeypatch.setattr(routes, "apertar_espaco", lambda: chamadas.append(True))
    resposta = cliente.post("/api/jogo/comecar")
    assert resposta.status_code == 202
    assert chamadas == [True]


def test_previa_sem_calibracao_retorna_400(cliente):
    assert cliente.get("/api/previa").status_code == 400


def test_previa_com_calibracao_mostra_imagem_e_confere(cliente, tela):
    _calibrar(cliente)
    _heartbeat(cliente)
    dados = cliente.get("/api/previa").get_json()
    assert dados["imagem"].startswith("data:image/png;base64,")
    assert dados["referencia"] is True
    assert dados["janela"] == "ok"


def test_parar_bot_responde(cliente):
    assert cliente.post("/api/bot/parar").status_code == 200


def test_salvar_e_ler_historico(cliente, app_teste):
    import app.db as banco

    banco.salvar_partida("2026-12-28T10:00:00", 12.5, 7, 2)
    partidas = cliente.get("/api/partidas").get_json()["partidas"]
    assert partidas[0]["saltos"] == 7
    assert cliente.get("/api/estatisticas").get_json()["melhor_duracao"] == 12.5
    cliente.delete("/api/partidas")
    assert cliente.get("/api/estatisticas").get_json()["total"] == 0


@pytest.mark.parametrize("rota", ["/", "/jogar", "/historico"])
def test_paginas_abrem(cliente, rota):
    resposta = cliente.get(rota)
    assert resposta.status_code == 200
    assert "Rex" in resposta.get_data(as_text=True)


def test_jogar_tem_os_controles_numa_coluna_ao_lado_do_jogo(cliente):
    # Os botões ficam numa coluna à direita do jogo, fora do quadro do jogo, para não cobrir a tela
    html = cliente.get("/jogar").get_data(as_text=True)
    assert 'id="jogo"' in html and 'scrolling="no"' in html
    inicio_quadro = html.index('class="card jogo-card"')
    fim_quadro = html.index("</section>", inicio_quadro)
    inicio_controles = html.index('class="card painel-controles"')
    assert inicio_quadro < fim_quadro < inicio_controles
    for id_ in ("btn-comecar", "btn-pausar", "iniciar-calibracao", "modo-bot", "ver-previa", "mensagem"):
        assert f'id="{id_}"' in html, id_
        posicao = html.index(f'id="{id_}"')
        assert posicao > inicio_controles, id_
        assert not (inicio_quadro < posicao < fim_quadro), id_
    assert 'data-passo="4"' in html


def test_calibracao_antiga_redireciona_para_jogar(cliente):
    resposta = cliente.get("/calibracao")
    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith("/jogar#calibracao")


def test_404_em_pagina_e_em_api(cliente):
    assert cliente.get("/rota-que-nao-existe").status_code == 404
    resposta = cliente.get("/api/rota-que-nao-existe")
    assert resposta.status_code == 404
    assert "erro" in resposta.get_json()


def test_funcoes_do_bot_rodam_fora_do_contexto_do_flask(cliente, tela, monkeypatch):
    """A thread do bot não tem contexto do Flask: o que ela chama não pode depender dele."""
    import threading

    capturadas = {}

    def iniciar(self, obter, contagem, ao_terminar, obter_foco=None):
        capturadas.update(obter=obter)
        return True

    monkeypatch.setattr(ControladorBot, "iniciar", iniciar)
    _calibrar(cliente)
    _heartbeat(cliente)
    assert cliente.post("/api/bot/iniciar").status_code == 202

    resultado = {}

    def na_thread_do_bot():
        try:
            resultado["area"] = capturadas["obter"]()
        except Exception as erro:  # o teste precisa ver o erro, não escondê-lo
            resultado["erro"] = erro

    thread = threading.Thread(target=na_thread_do_bot)
    thread.start()
    thread.join(timeout=5)

    assert "erro" not in resultado, resultado.get("erro")
    assert resultado["area"]["largura"] > 0


def test_bot_ligado_pela_api_nao_entra_em_erro(cliente, tela, monkeypatch):
    """Regressão: ligar o bot pela API não pode gerar 'Working outside of application context'.

    Usa a rota e a thread reais do bot. Só o teclado e a captura são simulados.
    """
    import sys
    import time
    import types

    import app.bot.jogador as jogador_mod
    from app.config import Config
    from PIL import Image

    teclas = []

    class FalhaDeSeguranca(Exception):
        pass

    monkeypatch.setitem(sys.modules, "pyautogui", types.SimpleNamespace(
        PAUSE=0, FAILSAFE=True, FailSafeException=FalhaDeSeguranca,
        press=teclas.append, keyDown=lambda tecla: None, keyUp=lambda tecla: None,
    ))
    # Tela parada: o bot espera o jogo e aperta espaço para começar
    monkeypatch.setattr(jogador_mod, "capturar", lambda calibracao, colorido=False: Image.new("L", (600, 150), 247))
    monkeypatch.setattr(Config, "CONTAGEM_REGRESSIVA", 0)

    _calibrar(cliente)
    _heartbeat(cliente)
    assert cliente.post("/api/bot/iniciar").status_code == 202

    prazo = time.monotonic() + 3
    while time.monotonic() < prazo and "space" not in teclas:
        _heartbeat(cliente)  # a página continua informando a posição do jogo
        time.sleep(0.1)
    estado = _heartbeat(cliente)["bot"]

    assert estado["fase"] == "parado", estado["mensagem"]
    assert "space" in teclas, "o bot deveria apertar espaço para começar"

    cliente.post("/api/bot/parar")
    prazo = time.monotonic() + 3
    while time.monotonic() < prazo and cliente.get("/api/status").get_json()["bot"]["ativo"]:
        time.sleep(0.05)
    assert cliente.get("/api/status").get_json()["bot"]["ativo"] is False
