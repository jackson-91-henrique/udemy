"""Simulação do jogo do dinossauro (modelo do Chrome) para medir o bot sem tela.

Não faz parte dos testes automáticos. Uso, a partir da pasta do projeto:
  python tests/simulacao_chrome.py . <sementes> <segundos> <pterodactilos_desde>
Opções por variável de ambiente:
  PERIODO=2        o bot lê a tela a cada N quadros
  LATENCIA=3       quadros entre apertar a tecla e o jogo reagir
  PRECISO=1        pulo agendado no instante calculado (como o bot real faz)
  INVERSAO_PX=28000  distância em que o fundo inverte (700 pontos no Chrome = 28000 px)
  FADE_S=0         segundos da troca gradual de cores (0 = troca instantânea)
  FIM_VISAO=600    até onde o bot enxerga à direita (padrão do projeto)
  PULO_COM_ABAIXADO=1  o Chrome ignora o pulo com 'para baixo' segurado (0 = modelo antigo)
Pterodáctilos batem as asas: a ponta de cima oscila 6 px a cada 8 quadros; o corpo (base) fica fixo.
"""
import os
import random
import sys

from PIL import Image, ImageDraw

RAIZ = sys.argv[1] if len(sys.argv) > 1 else str(__import__("pathlib").Path(__file__).resolve().parents[1])
SEMENTES = int(sys.argv[2]) if len(sys.argv) > 2 else 6
SEGUNDOS = float(sys.argv[3]) if len(sys.argv) > 3 else 30.0
PTEROS_DESDE = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
sys.path.insert(0, RAIZ)
import inspect  # noqa: E402

from app.bot import piloto as piloto_mod  # noqa: E402
from app.bot import visao as visao_mod  # noqa: E402
from app.bot.parametros import Parametros  # noqa: E402

NOVO = hasattr(visao_mod, "Obstaculo")
# FIM_VISAO: até onde o bot enxerga à direita (padrão do projeto: 420). Testado com outros valores.
P = Parametros(fim_visao=float(os.environ.get("FIM_VISAO", Parametros().fim_visao)))
FPS = 60
PERIODO = int(os.environ.get("PERIODO", "2"))
LATENCIA = int(os.environ.get("LATENCIA", "3"))
PRECISO = os.environ.get("PRECISO", "0") == "1"
INVERSAO_PX = float(os.environ.get("INVERSAO_PX", "28000"))
FADE_S = float(os.environ.get("FADE_S", "0"))
DEBUG = os.environ.get("DEBUG") == "1"
# No Chrome o pulo é ignorado enquanto a tecla para baixo está segurada (o dino abaixado não pula).
PULO_COM_ABAIXADO = os.environ.get("PULO_COM_ABAIXADO", "1") == "1"
CHAO = 140
CANVAS = (600, 150)
TEM_COR = "cego" in inspect.signature(piloto_mod.Piloto.decidir).parameters


def log(*a):
    if DEBUG:
        print(*a)


class Mundo:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.quadro = 0
        self.h = 0.0
        self.vy = 0.0
        self.abaixado = False
        self.obstaculos = []
        self.proximo_gap = 0.0
        self.passados = 0
        self.morreu_por = None
        self.pulos_ignorados = 0   # pulos apertados com o dino abaixado (o Chrome ignora)
        self.distancia = 0.0
        self.prox_inversao = INVERSAO_PX
        self.p_fade = 0.0          # 0 = fundo claro, 1 = fundo escuro
        self.alvo_fade = 0.0
        self.pedras = [(self.r.uniform(0, 600), self.r.choice([131, 134, 137])) for _ in range(8)]

    def cores(self):
        """Cor do fundo e dos objetos, pela troca de cores em andamento (CSS invert)."""
        return round(247 - 239 * self.p_fade), round(83 + 89 * self.p_fade)

    def velocidade(self):
        return min(13.0, 6.0 + 0.001 * self.quadro)

    def no_chao(self):
        return self.h <= 0 and self.vy == 0

    def caixa_dino(self):
        base = CHAO - self.h
        topo = base - (25 if (self.abaixado and self.no_chao()) else 47)
        return 50, topo, 94, base

    def _novo_obstaculo(self, v):
        if v >= PTEROS_DESDE and self.r.random() < 0.35:
            topo = self.r.choice([100, 75, 50])
            return {"w": 46, "topo": topo, "base": topo + 40, "tipo": "ptero", "topo_fixo": topo}
        if self.r.random() < 0.6:
            n = self.r.choice([1, 1, 1, 2, 3])
            w = n * 17 + (n - 1) * 3
            return {"w": w, "topo": 105, "base": CHAO, "tipo": "cacto"}
        n = self.r.choice([1, 1, 2])
        w = n * 25 + (n - 1) * 3
        return {"w": w, "topo": 90, "base": CHAO, "tipo": "cacto_grande"}

    def passo(self):
        if self.h > 0 or self.vy != 0:
            self.h += self.vy
            self.vy -= 0.6
            if self.h <= 0:
                self.h, self.vy = 0.0, 0.0
        v = self.velocidade()
        # Troca de cores: a cada INVERSAO_PX de distância o fundo alterna
        self.distancia += v
        if self.distancia >= self.prox_inversao:
            self.prox_inversao += INVERSAO_PX
            self.alvo_fade = 1.0 - self.alvo_fade
        if FADE_S <= 0:
            self.p_fade = self.alvo_fade
        elif self.p_fade != self.alvo_fade:
            passo_fade = 1.0 / (FADE_S * FPS)
            self.p_fade += max(-passo_fade, min(passo_fade, self.alvo_fade - self.p_fade))
        for o in self.obstaculos:
            o["x"] -= v
            if o["x"] + o["w"] < 50 and not o.get("contado"):
                o["contado"] = True
                self.passados += 1
            if o["tipo"] == "ptero":
                # Asas batendo: a ponta de cima oscila 6 px a cada 8 quadros; o corpo (base) não se move
                o["topo"] = o["topo_fixo"] - (6 if (self.quadro // 8) % 2 else 0)
        self.obstaculos = [o for o in self.obstaculos if o["x"] + o["w"] > -20]
        self.pedras = [((x - v) % 600, y) for x, y in self.pedras]
        ultimo = max((o["x"] + o["w"] for o in self.obstaculos), default=-1e9)
        if ultimo < 600 - self.proximo_gap:
            novo = self._novo_obstaculo(v)
            novo["x"] = 600.0
            self.obstaculos.append(novo)
            minimo = novo["w"] * v + 120 * 0.6
            self.proximo_gap = minimo * (1 + 0.5 * self.r.random())
        dx0, dtopo, dx1, dbase = self.caixa_dino()
        for o in self.obstaculos:
            if o["x"] < dx1 and o["x"] + o["w"] > dx0 and dtopo < o["base"] and dbase > o["topo"]:
                self.morreu_por = o["tipo"]
                return False
        self.quadro += 1
        return True

    def imagem(self):
        fundo, tinta = self.cores()
        img = Image.new("L", CANVAS, fundo)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 127, 599, 128), fill=tinta)
        for x, y in self.pedras:
            d.rectangle((int(x), y, int(x) + 1, y + 1), fill=tinta)
        x0, topo, x1, base = self.caixa_dino()
        d.rectangle((x0, topo, x1 - 1, base - 1), fill=tinta)
        for o in self.obstaculos:
            d.rectangle((int(o["x"]), o["topo"], int(o["x"] + o["w"]) - 1, o["base"] - 1), fill=tinta)
        return img


def criar_bot(t0):
    if NOVO:
        piloto = piloto_mod.Piloto(P, t0)

        def decidir(img, t):
            faixa = img.crop((P.inicio_visao, P.topo_visao, P.fim_visao, 150))
            obst = visao_mod.analisar(faixa, P, x0=P.inicio_visao, y0=P.topo_visao, escala=(1, 1))
            if TEM_COR:
                cego = not visao_mod.faixa_visivel(faixa, P, x0=P.inicio_visao, y0=P.topo_visao, escala=(1, 1))
                return piloto.decidir(obst, t, cego=cego)
            return piloto.decidir(obst, t)

        decidir.confirmar = piloto.confirmar_pulo_planejado
        return decidir
    piloto = piloto_mod.Piloto(P)

    def decidir(img, t):
        return piloto.decidir(visao_mod.analisar(img, P), t)

    decidir.confirmar = lambda t: None
    return decidir


def rodar(seed):
    mundo = Mundo(seed)
    bot = criar_bot(0.0)
    eventos = {}
    agendado = None
    max_quadros = int(SEGUNDOS * FPS)
    while mundo.quadro < max_quadros:
        q = mundo.quadro
        for acao in eventos.pop(q, []):
            if acao[0] == "pular" and PULO_COM_ABAIXADO and mundo.abaixado:
                mundo.pulos_ignorados += 1
                log(f"{q/FPS:6.3f} pulo IGNORADO (dino abaixado)")
            elif acao[0] == "pular" and mundo.no_chao():
                mundo.vy = 10.0
                log(f"{q/FPS:6.3f} PULO aplicado")
            elif acao[0] == "pular":
                log(f"{q/FPS:6.3f} pulo IGNORADO (no ar)")
            elif acao[0] == "abaixar":
                mundo.abaixado = acao[1]
        if agendado is not None and agendado == q:
            eventos.setdefault(q + LATENCIA, []).append(("pular",))
            bot.confirmar(q / FPS)
            agendado = None
        if q % PERIODO == 0:
            cmd = bot(mundo.imagem(), q / FPS)
            pular_em = getattr(cmd, "pular_em", None)
            real = [(round(o["x"]), o["w"], o["tipo"], o["base"]) for o in mundo.obstaculos if o["x"] < 420 and o["x"] + o["w"] > 90]
            log(f"{q/FPS:6.3f} obs pular={cmd.pular} pular_em={None if pular_em is None else round(pular_em,3)} abaixado={cmd.abaixado} h={round(mundo.h,1)} real={real[:2]}")
            if cmd.pular:
                eventos.setdefault(q + LATENCIA, []).append(("pular",))
                agendado = None
            elif PRECISO and NOVO and pular_em is not None:
                envio = q + round((pular_em - LATENCIA / FPS) * FPS)
                if envio <= q:
                    eventos.setdefault(q + LATENCIA, []).append(("pular",))
                    bot.confirmar(q / FPS)
                    agendado = None
                elif agendado is None or abs(envio - agendado) > 2:
                    agendado = envio
            elif NOVO and pular_em is not None:
                if pular_em - LATENCIA / FPS <= 0:
                    eventos.setdefault(q + LATENCIA, []).append(("pular",))
                    bot.confirmar(q / FPS)
            else:
                agendado = None
            eventos.setdefault(q + LATENCIA, []).append(("abaixar", cmd.abaixado))
        if not mundo.passo():
            break
    return mundo


if __name__ == "__main__":
    resultados = []
    for seed in range(SEMENTES):
        m = rodar(seed)
        resultados.append((m.quadro / FPS, m.passados, m.morreu_por, m.pulos_ignorados))
    tempo = sum(r[0] for r in resultados) / len(resultados)
    passados = sum(r[1] for r in resultados) / len(resultados)
    vivos = sum(1 for r in resultados if r[2] is None)
    mortes = {}
    for r in resultados:
        if r[2]:
            mortes[r[2]] = mortes.get(r[2], 0) + 1
    print(f"{'NOVO' if NOVO else 'ANTIGO'} seeds={SEMENTES} seg={SEGUNDOS} pteros_desde={PTEROS_DESDE} inversao={INVERSAO_PX:.0f}px fade={FADE_S}s")
    print(f"  tempo medio: {tempo:.1f}s | obstaculos passados (media): {passados:.1f} | sobreviveram ao limite: {vivos}/{SEMENTES}")
    print(f"  mortes por tipo: {mortes}")
    if NOVO:
        print(f"  pulos ignorados (abaixado): {sum(r[3] for r in resultados)} | duck-on: {PULO_COM_ABAIXADO}")
