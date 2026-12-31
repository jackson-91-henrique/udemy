"""Cenas de dois cactos próximos: o bot morre ou sobrevive? (ferramenta, não é um teste automático).

Uso, a partir da pasta do projeto:  python tests/cenas_cadeia.py .

Cada cena tem um cacto e um segundo cacto a uma distância (gap) em px. O bot é emulado como no
jogador.py (primeiro o pulo agendado, depois a decisão do quadro) e a física do Chrome decide se
ele colidiu. Com a velocidade inicial correta, as cenas isolam o efeito da cadeia de pulos.
"""
import sys

RAIZ = sys.argv[1] if len(sys.argv) > 1 else "."
sys.path.insert(0, RAIZ)

from app.bot.parametros import Parametros  # noqa: E402
from app.bot.piloto import Piloto  # noqa: E402
from app.bot.visao import Obstaculo  # noqa: E402

P = Parametros()
FPS = 60
DURACAO = 2.2


def inicios_fieis(piloto, obstaculos_do_instante, duracao):
    """Mesma ordem do jogador.py: primeiro o pulo agendado (se chegou a hora), depois a decisão."""
    pendente, inicios, t = None, [], 0.0
    while t < duracao:
        if pendente is not None and t >= pendente:
            piloto.confirmar_pulo_planejado(t)
            inicios.append(piloto._inicio_pulo)
            pendente = None
        comando = piloto.decidir(obstaculos_do_instante(t), t)
        if comando.pular:
            inicios.append(t + P.latencia)
            pendente = None
        elif comando.pular_em is not None:
            pendente = t + comando.pular_em - P.latencia
        else:
            pendente = None
        t += 1 / FPS
    return inicios


def colidiu(inicios, cactos, v):
    """Física do Chrome: pulo com vel 10 px/quadro e gravidade 0,6. Colide se o dino (93-h .. 140-h) cruza o cacto."""
    pulos_q = sorted(round(s * FPS) for s in inicios)
    h, vy, alturas = 0.0, 0.0, []
    for q in range(int(DURACAO * FPS)):
        if q in pulos_q and h <= 0 and vy == 0:
            vy = 10.0
        if h > 0 or vy != 0:
            h += vy
            vy -= 0.6
            if h <= 0:
                h, vy = 0.0, 0.0
        alturas.append(h)
    for x0, largura, topo, base in cactos:
        for q, h in enumerate(alturas):
            t = q / FPS
            if x0 - v * t < 94 and x0 + largura - v * t > 50 and (140 - h) > topo and (93 - h) < base:
                return True
    return False


def cena(v, largura_2, gap):
    x1 = 300.0
    x2 = x1 + 17 + gap
    obstaculos = lambda t: [  # noqa: E731
        Obstaculo(x1=x1 - v * t + 17, topo=105, base=140, x0=x1 - v * t),
        Obstaculo(x1=x2 - v * t + largura_2, topo=105, base=140, x0=x2 - v * t),
    ]
    piloto = Piloto(P, 0.0)
    piloto.velocidade.velocidade = v           # a velocidade já foi medida (cenas isolam a cadeia)
    piloto.velocidade._medido = True
    inicios = inicios_fieis(piloto, obstaculos, DURACAO)
    return colidiu(inicios, [(x1, 17, 105, 140), (x2, largura_2, 105, 140)], v), inicios


if __name__ == "__main__":
    total = mortes = 0
    for v in (360.0, 400.0, 440.0, 480.0):
        for largura_2 in (17, 25):
            for gap in range(150, 262, 4):
                morreu, _ = cena(v, largura_2, gap)
                total += 1
                mortes += morreu
    print(f"cenas={total} mortes={mortes} ({100 * mortes / total:.0f}%)")
