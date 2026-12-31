"""Integração: o loop do bot joga num mundo simulado e para quando a área deixa de valer."""
import sys
import threading
import time
import types

from PIL import Image, ImageDraw

import app.bot.jogador as jogador_mod
from app.bot.janela import JanelaMudou
from app.bot.jogador import JogadorRex

VELOCIDADE = 360.0
ALTURA_PULO = 80.0
DURACAO_PULO = 0.55


def _recortador(mundo):
    """Captura falsa: devolve só a área pedida do quadro, como a tela de verdade."""
    def capturar(area, colorido=False):
        x, y, largura, altura = area["x"], area["y"], area["largura"], area["altura"]
        return mundo.quadro().crop((x, y, x + largura, y + altura))
    return capturar


class MundoFalso:
    """Um dinossauro, obstáculos que se movem e uma tela que muda conforme o jogo."""

    def __init__(self):
        self.iniciado = False
        self.batido = False
        self.pulo_t = None
        self.abaixado = False
        self.obstaculos = []
        self.proximo_spawn = 0.0
        self.colisoes = 0
        self.saltos_no_jogo = 0
        self.espaco_pendente = False

    def apertar_espaco(self):
        self.espaco_pendente = True

    def definir_abaixado(self, valor):
        self.abaixado = valor

    def _altura_do_pulo(self, agora):
        if self.pulo_t is None or not (0 <= agora - self.pulo_t <= DURACAO_PULO):
            return 0.0
        fase = (agora - self.pulo_t - DURACAO_PULO / 2) / (DURACAO_PULO / 2)
        return ALTURA_PULO * (1 - fase * fase)

    def _x_obstaculo(self, instante, agora):
        return 600 - VELOCIDADE * (agora - instante)

    def _dino_caixa(self, agora):
        altura = self._altura_do_pulo(agora)
        base = 140 - altura
        topo = 115 if (altura == 0 and self.abaixado) else base - 47
        return 50, topo, 94, base

    def _colidiu(self, agora):
        dx0, dy0, dx1, dy1 = self._dino_caixa(agora)
        for tipo, instante in self.obstaculos:
            x0 = self._x_obstaculo(instante, agora)
            largura, (oy0, oy1) = (20, (90, 140)) if tipo == "cacto" else (46, (98, 110))
            if x0 + largura > dx0 and x0 < dx1 and oy1 > dy0 and oy0 < dy1:
                return True
        return False

    def quadro(self, _calibracao=None):
        agora = time.perf_counter()
        if self.espaco_pendente:
            self.espaco_pendente = False
            if not self.iniciado or self.batido:
                self.iniciado, self.batido = True, False
                self.obstaculos = []
                self.proximo_spawn = agora + 1.0
                self.pulo_t = None
            elif self._altura_do_pulo(agora) == 0 and not self.abaixado:
                self.pulo_t = agora
                self.saltos_no_jogo += 1
        if self.iniciado and not self.batido:
            if agora >= self.proximo_spawn:
                tipo = "cacto" if len(self.obstaculos) % 2 == 0 else "ptero"
                self.obstaculos.append((tipo, agora))
                self.proximo_spawn = agora + 1.6
            if self._colidiu(agora):
                self.batido = True
                self.colisoes += 1
        return self._desenhar(agora)

    def _desenhar(self, agora):
        imagem = Image.new("L", (600, 150), 247)
        d = ImageDraw.Draw(imagem)
        d.rectangle((0, 127, 599, 128), fill=83)
        dx0, dy0, dx1, dy1 = self._dino_caixa(agora)
        d.rectangle((dx0, dy0, dx1 - 1, dy1 - 1), fill=83)
        for tipo, instante in self.obstaculos:
            x0 = int(self._x_obstaculo(instante, agora))
            if tipo == "cacto":
                d.rectangle((x0, 90, x0 + 19, 139), fill=83)
            else:
                d.rectangle((x0, 98, x0 + 45, 109), fill=83)
        return imagem


def _teclado_falso(mundo):
    class FalhaDeSeguranca(Exception):
        pass

    return types.SimpleNamespace(
        PAUSE=0,
        FAILSAFE=True,
        FailSafeException=FalhaDeSeguranca,
        press=lambda tecla: mundo.apertar_espaco() if tecla == "space" else None,
        keyDown=lambda tecla: mundo.definir_abaixado(True) if tecla == "down" else None,
        keyUp=lambda tecla: mundo.definir_abaixado(False) if tecla == "down" else None,
    )


def test_bot_sobrevive_a_varios_obstaculos(monkeypatch):
    mundo = MundoFalso()
    monkeypatch.setitem(sys.modules, "pyautogui", _teclado_falso(mundo))
    monkeypatch.setattr(jogador_mod, "capturar", _recortador(mundo))

    parar = threading.Event()
    jogador = JogadorRex({"x": 0, "y": 0, "largura": 600, "altura": 150}, parar, contagem=0)
    thread = threading.Thread(target=jogador.executar, daemon=True)
    thread.start()
    time.sleep(5.0)
    parar.set()
    thread.join(timeout=5)

    assert mundo.iniciado, "o bot deveria apertar espaço para começar"
    assert mundo.saltos_no_jogo >= 2, "o bot deveria pular os cactos"
    assert mundo.colisoes == 0, "o bot não deveria bater nos obstáculos"


def test_bot_para_e_avisa_o_motivo_quando_a_area_deixa_de_valer(monkeypatch):
    mundo = MundoFalso()
    monkeypatch.setitem(sys.modules, "pyautogui", _teclado_falso(mundo))
    chamadas = {"n": 0}

    def obter_area():
        chamadas["n"] += 1
        if chamadas["n"] > 30:
            raise JanelaMudou("tamanho")
        return {"x": 0, "y": 0, "largura": 600, "altura": 150}

    monkeypatch.setattr(jogador_mod, "capturar", _recortador(mundo))
    encerramentos = []
    relatos = []
    jogador = JogadorRex(obter_area, threading.Event(), relatorio=lambda fase, msg, **d: relatos.append((fase, msg)),
                         contagem=0, ao_encerrar=encerramentos.append)
    jogador.executar()

    assert encerramentos == ["tamanho"]
    assert relatos[-1][0] == "erro"
    assert "calibre de novo" in relatos[-1][1]


def test_sem_foco_o_bot_nao_aperta_nada_e_retoma_quando_volta(monkeypatch):
    mundo = MundoFalso()
    monkeypatch.setitem(sys.modules, "pyautogui", _teclado_falso(mundo))
    monkeypatch.setattr(jogador_mod, "capturar", _recortador(mundo))
    foco = {"ativo": False}
    parar = threading.Event()
    jogador = JogadorRex({"x": 0, "y": 0, "largura": 600, "altura": 150}, parar, contagem=0,
                         obter_foco=lambda: foco["ativo"])
    thread = threading.Thread(target=jogador.executar, daemon=True)
    thread.start()
    time.sleep(1.5)                          # sem foco: nenhuma tecla pode ter saído
    assert not mundo.iniciado
    foco["ativo"] = True
    time.sleep(2.0)
    parar.set()
    thread.join(timeout=5)
    assert mundo.iniciado, "ao voltar ao foco, o bot deveria começar o jogo"


def test_pausa_fora_de_foco_no_meio_da_partida_nao_encerra_nem_grava(monkeypatch):
    # Regressão: perder o foco com o jogo parado, e voltar, virava "fim de partida" na primeira leitura.
    # Isso disparava a conferência de referência e apagava a calibração. Agora a pausa não conta.
    mundo = MundoFalso()
    monkeypatch.setitem(sys.modules, "pyautogui", _teclado_falso(mundo))
    congelado = {"quadro": None}
    recortar = _recortador(mundo)

    def capturar(area, colorido=False):
        if congelado["quadro"] is None:
            return recortar(area, colorido)
        x, y, largura, altura = area["x"], area["y"], area["largura"], area["altura"]
        return congelado["quadro"].crop((x, y, x + largura, y + altura))

    monkeypatch.setattr(jogador_mod, "capturar", capturar)
    foco = {"ativo": True}
    fases = []
    gravadas = []
    parar = threading.Event()
    jogador = JogadorRex({"x": 0, "y": 0, "largura": 600, "altura": 150}, parar,
                         relatorio=lambda fase, msg, **dados: fases.append(fase),
                         ao_terminar_partida=lambda *dados: gravadas.append(dados),
                         contagem=0, obter_foco=lambda: foco["ativo"])
    thread = threading.Thread(target=jogador.executar, daemon=True)
    thread.start()

    prazo = time.monotonic() + 6
    while "jogando" not in fases and time.monotonic() < prazo:
        time.sleep(0.05)
    assert "jogando" in fases, "a partida deveria ter começado"
    time.sleep(0.3)

    # Sai do foco e o jogo congela (a tela não muda), como numa pausa
    foco["ativo"] = False
    congelado["quadro"] = mundo.quadro().copy()
    time.sleep(0.2)
    gravadas_antes = len(gravadas)
    time.sleep(3.0)
    # Volta o foco com a tela ainda parada
    foco["ativo"] = True
    time.sleep(0.5)
    parar.set()
    thread.join(timeout=5)

    assert len(gravadas) == gravadas_antes, "a pausa fora de foco não pode encerrar nem gravar a partida"
    assert thread.is_alive() is False


def test_jogo_fora_da_tela_pausa_e_retoma_sem_parar(monkeypatch):
    # Regressão: rolar a página ou trocar de aba parava o bot de vez. Agora ele espera o jogo voltar.
    mundo = MundoFalso()
    monkeypatch.setitem(sys.modules, "pyautogui", _teclado_falso(mundo))
    monkeypatch.setattr(jogador_mod, "capturar", _recortador(mundo))
    visivel = {"ok": False}

    def calibracao():
        if not visivel["ok"]:
            raise JanelaMudou("fora_da_tela")
        return {"x": 0, "y": 0, "largura": 600, "altura": 150}

    parar = threading.Event()
    jogador = JogadorRex(calibracao, parar, contagem=0)
    thread = threading.Thread(target=jogador.executar, daemon=True)
    thread.start()
    time.sleep(1.0)
    assert thread.is_alive(), "o bot não deveria parar só por causa da tela"
    assert not mundo.iniciado
    visivel["ok"] = True
    time.sleep(2.0)
    parar.set()
    thread.join(timeout=5)
    assert mundo.iniciado, "ao voltar à tela, o bot deveria retomar"
