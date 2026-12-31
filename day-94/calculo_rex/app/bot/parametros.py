"""Parâmetros do bot.

As medidas são "unidades lógicas" do jogo: o canvas do Chrome tem 600 x 150.
A calibração converte essas unidades em pixels reais da tela.

Os números do dinossauro e do pulo seguem o jogo original do Chrome: velocidade de
6 px por quadro no início (até 13), pulo com velocidade inicial de 10 px por quadro e
gravidade de 0,6 por quadro, a 60 quadros por segundo.
"""
from dataclasses import dataclass

LARGURA_LOGICA = 600
ALTURA_LOGICA = 150


@dataclass(frozen=True)
class Parametros:
    # Dinossauro: caixa de colisão em pé e abaixado
    x_dino_direita: float = 94.0      # frente
    x_dino_traseira: float = 50.0     # costas
    topo_em_pe: float = 93.0          # topo em pé: acima disso a cabeça está livre
    topo_abaixado: float = 115.0      # topo abaixado
    base_chao: float = 140.0          # pés, sobre o chão

    # Faixa de visão: à frente do dinossauro e abaixo do placar
    inicio_visao: float = 98.0
    # Até a borda direita do canvas: obstáculos são vistos ~0,5 s antes (a cadeia de pulos precisa disso)
    fim_visao: float = 600.0
    topo_visao: float = 45.0

    # Obstáculo que pede pulo: a base fica abaixo de onde o dinossauro abaixado ficaria
    base_pulo: float = 118.0

    # Pulo: altura de pico e tempo no ar. Valores da integração discreta a 60 quadros por segundo
    # (velocidade 10 px/quadro, gravidade 0,6): o pulo dura 35 quadros e o pico fica perto de 88.
    altura_pulo: float = 88.0
    duracao_pulo: float = 0.583
    folga_altura: float = 4.0         # folga acima do obstáculo ao calcular o pulo
    margem_acao: float = 0.06         # folga, em segundos, ao abaixar
    latencia: float = 0.05            # tempo entre apertar a tecla e o jogo reagir

    # Visão
    contraste: int = 60
    largura_minima: float = 3.0       # trechos mais finos que isso são pontinhos
    altura_minima: float = 6.0        # e trechos mais baixos são restos do chão

    # Velocidade do cenário, em unidades por segundo
    velocidade_inicial: float = 360.0      # 6 px por quadro
    aceleracao: float = 3.6                # o jogo ganha 0,06 px por quadro a cada segundo
    velocidade_maxima_jogo: float = 780.0  # 13 px por quadro
    velocidade_minima: float = 240.0
    velocidade_maxima: float = 900.0       # limite para medidas da tela

    # Início e fim da partida
    limiar_movimento: float = 0.0008
    tempo_parado: float = 0.9
    intervalo_quadro: float = 0.008
