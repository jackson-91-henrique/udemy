"""Visão: lê um quadro do jogo e devolve os obstáculos à frente do dinossauro.

Cada obstáculo é um trecho contínuo de colunas com pixels de objeto (escuros, ou claros no
modo noturno). Para cada um o bot mede a borda direita, o topo e a base. A base diz o que
fazer com ele:

- base abaixo de base_pulo: encosta na altura do dinossauro abaixado → PULAR (cacto, pterodáctilo baixo);
- base entre topo_em_pe e base_pulo: pterodáctilo na altura da cabeça → ABAIXAR;
- base acima de topo_em_pe: passa por cima da cabeça → IGNORAR.

Não há mais abertura morfológica: ela apagava as pontas finas (bico e asas dos
pterodáctilos) e empurrava a borda da frente para a direita, fazendo o bot reagir tarde.
"""
from dataclasses import dataclass
from typing import Optional

from PIL import Image, ImageChops, ImageDraw, ImageStat

from .parametros import ALTURA_LOGICA, LARGURA_LOGICA, Parametros

PULAR, ABAIXAR, IGNORAR = "pular", "abaixar", "ignorar"
CORES = {PULAR: (34, 197, 94), ABAIXAR: (250, 204, 21), IGNORAR: (148, 163, 184)}
ROTULOS = {PULAR: "PULAR", ABAIXAR: "ABAIXAR", IGNORAR: ""}


def tipo_do_obstaculo(base: float, p: Parametros) -> str:
    if base >= p.base_pulo:
        return PULAR
    if base > p.topo_em_pe:
        return ABAIXAR
    return IGNORAR


@dataclass(frozen=True)
class Obstaculo:
    x1: float                      # borda direita, em unidades do jogo
    topo: float
    base: float
    x0: Optional[float] = None     # borda esquerda; None se ele começou antes da faixa de visão

    def tipo(self, p: Parametros) -> str:
        return tipo_do_obstaculo(self.base, p)


def escalas(largura_px: int, altura_px: int) -> tuple[float, float]:
    """Quantos pixels da tela valem 1 unidade do jogo, para um quadro inteiro do canvas."""
    return largura_px / LARGURA_LOGICA, altura_px / ALTURA_LOGICA


def _cor_de_fundo(cinza: Image.Image) -> int:
    histograma = cinza.histogram()
    return histograma.index(max(histograma))


LIMITE_MINIMO = 8   # menor diferença de tom que ainda conta como objeto


def _limiar(cinza: Image.Image, p: Parametros) -> int:
    """Diferença de tom que conta como objeto, acompanhando o contraste da imagem.

    Com o contraste normal (fundo claro, objetos cinza) vale p.contraste. Na troca de cores o
    contraste cai, e o limite cai junto (30% do contraste, com mínimo de LIMITE_MINIMO). Assim o
    bot continua vendo obstáculos com contraste baixo, em vez de ficar cego por muito tempo.
    """
    histograma = cinza.histogram()
    fundo = histograma.index(max(histograma))
    tons_de_objeto = [(histograma[t], t) for t in range(256) if abs(t - fundo) > 12 and histograma[t] > 0]
    if not tons_de_objeto:
        return LIMITE_MINIMO
    _, objeto = max(tons_de_objeto)
    contraste = abs(fundo - objeto)
    return max(LIMITE_MINIMO, min(p.contraste, round(0.3 * contraste)))


def analisar(cinza: Image.Image, p: Parametros, x0: float = 0.0, y0: float = 0.0,
             escala: Optional[tuple[float, float]] = None) -> list[Obstaculo]:
    """Acha os obstáculos na imagem.

    x0 e y0 são a coluna e a linha lógicas onde a imagem começa (0, 0 para o canvas inteiro).
    escala é (pixels por unidade em x, pixels por unidade em y); se faltar, vale para o canvas inteiro.
    """
    ex, ey = escalas(*cinza.size) if escala is None else escala
    fundo = _cor_de_fundo(cinza)
    limiar = _limiar(cinza, p)
    tabela = [255 if abs(tom - fundo) > limiar else 0 for tom in range(256)]
    mascara = cinza.point(tabela)
    largura, altura = mascara.size

    px0 = max(0, round((p.inicio_visao - x0) * ex))
    px1 = min(largura, round((p.fim_visao - x0) * ex))
    py0 = max(0, round((p.topo_visao - y0) * ey))
    if px1 - px0 < 2 or altura - py0 < 2:
        return []
    recorte = mascara.crop((px0, py0, px1, altura))
    w, h = recorte.size
    dados = recorte.tobytes()
    linhas = [dados[y * w:(y + 1) * w] for y in range(h)]

    # Linha do chão: quase toda a largura tem objeto. Ela não separa obstáculos (se separasse,
    # tudo viraria um trecho só); ela só é descartada quando sozinha tem altura de chão.
    chao = [linha.count(255) > 0.5 * w for linha in linhas]

    # Colunas com algum objeto acima do chão, em um único número (um byte 0 ou 255 por coluna)
    acumulado = 0
    for linha, e_chao in zip(linhas, chao):
        if not e_chao:
            acumulado |= int.from_bytes(linha, "big")
    colunas = acumulado.to_bytes(w, "big")

    trechos = []
    i = 0
    while i < w:
        if colunas[i]:
            j = i
            while j < w and colunas[j]:
                j += 1
            trechos.append([i, j])
            i = j
        else:
            i += 1

    # Une trechos separados por menos de 1 unidade (um cacto com um vão, por exemplo)
    folga = max(1, round(ex))
    fundidos: list[list[int]] = []
    for a, b in trechos:
        if fundidos and a - fundidos[-1][1] <= folga:
            fundidos[-1][1] = b
        else:
            fundidos.append([a, b])

    linhas_int = [int.from_bytes(linha, "big") for linha in linhas]
    obstaculos = []
    for a, b in fundidos:
        if b >= w:
            # Ainda está entrando pela direita: só vale quando aparecer inteiro
            continue
        if (b - a) < p.largura_minima * ex:
            continue
        mascara_trecho = int.from_bytes(bytes(a) + b"\xff" * (b - a) + bytes(w - b), "big")
        linhas_do_trecho = [y for y, linha in enumerate(linhas_int) if linha & mascara_trecho]
        # Na mesma coluna pode haver um pterodáctilo no alto e pedrinhas no chão: cada faixa
        # vertical contínua é um obstáculo próprio, para não misturar as alturas.
        for topo_px, base_px in _faixas_verticais(linhas_do_trecho):
            topo = y0 + (py0 + topo_px) / ey
            base = y0 + (py0 + base_px + 1) / ey
            if base - topo < p.altura_minima:
                continue
            obstaculos.append(Obstaculo(
                x1=x0 + (px0 + b) / ex,
                topo=topo,
                base=base,
                x0=None if a == 0 else x0 + (px0 + a) / ex,
            ))
    return obstaculos


def _faixas_verticais(linhas: list[int]) -> list[tuple[int, int]]:
    """Agrupa as linhas com objeto em faixas contínuas: [(primeira, última), ...]."""
    faixas: list[tuple[int, int]] = []
    for y in linhas:
        if faixas and y - faixas[-1][1] <= 1:
            faixas[-1] = (faixas[-1][0], y)
        else:
            faixas.append((y, y))
    return faixas


def fracao_alterada(atual: Image.Image, referencia: Optional[Image.Image], limiar: int = 30) -> float:
    """Fração (0 a 1) de pixels que mudaram de forma visível entre duas capturas."""
    if referencia is None or referencia.size != atual.size:
        return 0.0
    mudou = ImageChops.difference(atual, referencia).point(lambda tom: 255 if tom > limiar else 0)
    return ImageStat.Stat(mudou).mean[0] / 255


def desenhar_obstaculos(imagem: Image.Image, obstaculos: list[Obstaculo], p: Parametros,
                        escala: Optional[tuple[float, float]] = None) -> Image.Image:
    """Desenha a frente do dinossauro e a caixa de cada obstáculo (prévia)."""
    saida = imagem.convert("RGB")
    largura, altura = saida.size
    ex, ey = escalas(largura, altura) if escala is None else escala
    desenho = ImageDraw.Draw(saida)
    x_frente = p.x_dino_direita * ex
    desenho.line([(x_frente, 0), (x_frente, altura)], fill=(239, 68, 68), width=2)
    for obstaculo in obstaculos:
        tipo = obstaculo.tipo(p)
        cor = CORES[tipo]
        x0 = obstaculo.x0 if obstaculo.x0 is not None else p.inicio_visao
        caixa = (round(x0 * ex), round(obstaculo.topo * ey), round(obstaculo.x1 * ex), round(obstaculo.base * ey))
        desenho.rectangle(caixa, outline=cor, width=2)
        if ROTULOS[tipo]:
            desenho.text((caixa[0] + 4, caixa[1] + 2), ROTULOS[tipo], fill=cor)
    return saida


def area_de_visao(calibracao: dict, p: Parametros) -> dict:
    """Área da tela (em pixels) que cobre só a faixa de visão do bot: menos pixels, leitura mais rápida."""
    ex = calibracao["largura"] / LARGURA_LOGICA
    ey = calibracao["altura"] / ALTURA_LOGICA
    return {
        "x": round(calibracao["x"] + p.inicio_visao * ex),
        "y": round(calibracao["y"] + p.topo_visao * ey),
        "largura": round((p.fim_visao - p.inicio_visao) * ex),
        "altura": round((ALTURA_LOGICA - p.topo_visao) * ey),
    }


def escala_da_calibracao(calibracao: dict) -> tuple[float, float]:
    """Pixels por unidade do jogo, para a área inteira da calibração."""
    return calibracao["largura"] / LARGURA_LOGICA, calibracao["altura"] / ALTURA_LOGICA


def faixa_visivel(cinza: Image.Image, p: Parametros, x0: float = 0.0, y0: float = 0.0,
                  escala: Optional[tuple[float, float]] = None) -> bool:
    """True se a linha do chão aparece na faixa de visão.

    Sem a linha do chão a tela está ilegível: acontece no meio da troca de cores (o jogo inverte
    o fundo aos poucos, e no meio da troca o contraste some). Nesse caso o bot não consegue ver
    obstáculos e precisa seguir com o que já sabia, em vez de achar que o cenário ficou vazio.
    """
    ex, ey = escalas(*cinza.size) if escala is None else escala
    fundo = _cor_de_fundo(cinza)
    limiar = _limiar(cinza, p)
    tabela = [255 if abs(tom - fundo) > limiar else 0 for tom in range(256)]
    mascara = cinza.point(tabela)
    largura, altura = mascara.size
    px0 = max(0, round((p.inicio_visao - x0) * ex))
    px1 = min(largura, round((p.fim_visao - x0) * ex))
    py0 = max(0, round((p.topo_visao - y0) * ey))
    if px1 - px0 < 2 or altura - py0 < 2:
        return False
    recorte = mascara.crop((px0, py0, px1, altura))
    w, h = recorte.size
    dados = recorte.tobytes()
    return any(dados[y * w:(y + 1) * w].count(255) > 0.5 * w for y in range(h))
