"""Calibração da área do jogo.

O usuário clica em três pontos do dinossauro parado: topo da cabeça, base dos pés e frente
do focinho. Esses cliques são só um guia: o site procura o dinossauro nos pixels da própria
tela, mede a altura exata e calcula a escala. Assim, cliques um pouco imprecisos não
estragam a leitura. Ao fim, guarda a área, a posição e o tamanho do jogo e um recorte de
referência para conferir a tela depois.
"""
import json

from PIL import Image

from ..config import CALIBRACAO_PATH
from .captura import capturar
from .referencia import invalidar_referencia, salvar_referencia
from .parametros import LARGURA_LOGICA

ALTURA_DINO = 47        # altura do dinossauro em pé, em unidades do jogo
PES_Y = 140             # linha dos pés dentro do canvas
FRENTE_X = 94           # coluna da frente do dinossauro dentro do canvas
LARGURA_JOGO = 600
ALTURA_JOGO = 150
CONTRASTE = 60          # diferença de tom que conta como objeto
MIN_PIXELS_LINHA = 8    # pixels de objeto numa linha para ela fazer parte do dinossauro
ESCALA_MINIMA = 0.8
ESCALA_MAXIMA = 6.0
AJUSTE_MAXIMO = 0.25    # o refinamento não pode mudar a altura do dinossauro em mais de 25%
CAMPOS = ("x", "y", "largura", "altura")
MSG_NAO_ACHOU = "Não encontrei o dinossauro nesses cliques. Clique mais perto dele e tente de novo."


def _ponto(valor) -> dict:
    try:
        return {"x": int(valor["x"]), "y": int(valor["y"])}
    except (KeyError, TypeError, ValueError):
        raise ValueError("Cada clique precisa ter x e y como números.")


def _tamanho(valor) -> dict:
    try:
        return {"w": int(valor["w"]), "h": int(valor["h"])}
    except (KeyError, TypeError, ValueError):
        raise ValueError("A calibração não recebeu o tamanho do jogo. Recarregue a página e calibre de novo.")


def validar_calibracao(dados) -> dict:
    """Valida a calibração salva. Lança ValueError com mensagem em português."""
    try:
        limpo = {campo: int(dados[campo]) for campo in CAMPOS}
    except (KeyError, TypeError, ValueError):
        raise ValueError("A calibração está incompleta. Calibre de novo.")
    if limpo["largura"] < 200 or limpo["altura"] < 50:
        raise ValueError("A área do jogo ficou pequena demais. Calibre de novo.")
    limpo["origem"] = _ponto(dados.get("origem"))
    limpo["tamanho"] = _tamanho(dados.get("tamanho"))
    if dados.get("escala") is not None:
        limpo["escala"] = round(float(dados["escala"]), 4)
    return limpo


def salvar_calibracao(dados) -> dict:
    limpo = validar_calibracao(dados)
    CALIBRACAO_PATH.parent.mkdir(parents=True, exist_ok=True)
    CALIBRACAO_PATH.write_text(json.dumps(limpo, indent=2), encoding="utf-8")
    return limpo


def carregar_calibracao() -> dict | None:
    if not CALIBRACAO_PATH.exists():
        return None
    try:
        return validar_calibracao(json.loads(CALIBRACAO_PATH.read_text(encoding="utf-8")))
    except (ValueError, json.JSONDecodeError):
        return None


def deslocar_calibracao(calibracao: dict, dx: int, dy: int) -> dict:
    """Aplica um pequeno ajuste de posição e guarda a calibração corrigida."""
    corrigida = {**calibracao, "x": calibracao["x"] + dx, "y": calibracao["y"] + dy}
    return salvar_calibracao(corrigida)


def invalidar_calibracao() -> None:
    """Apaga a calibração e a referência: é preciso calibrar de novo."""
    CALIBRACAO_PATH.unlink(missing_ok=True)
    invalidar_referencia()


def localizar_dinossauro(cinza: Image.Image, ox: float, oy: float, escala: float) -> tuple[int, int, int]:
    """Acha o topo, a base dos pés e a frente do dinossauro numa captura em tons de cinza.

    (ox, oy) é a posição, na captura, da origem do canvas e escala é o tamanho de uma
    unidade do jogo em pixels. Devolve (topo, base, frente) em coordenadas da captura.
    """
    e = escala
    largura, altura = cinza.size
    x0 = max(0, int(ox + 40 * e))
    x1 = min(largura, int(ox + 97 * e))
    y0 = max(0, int(oy + 60 * e))
    y1 = min(altura, int(oy + 150 * e))
    if x1 - x0 < 10 or y1 - y0 < 10:
        raise ValueError(MSG_NAO_ACHOU)
    regiao = cinza.crop((x0, y0, x1, y1))
    histograma = regiao.histogram()
    fundo = histograma.index(max(histograma))
    mascara = regiao.point([255 if abs(tom - fundo) > CONTRASTE else 0 for tom in range(256)])
    pix = mascara.load()
    w, h = mascara.size
    por_linha = [sum(1 for x in range(w) if pix[x, y]) for y in range(h)]

    # A linha do chão atravessa a região toda: ela e as duas linhas vizinhas não contam
    chao = set()
    for y in range(h):
        if por_linha[y] > 0.6 * w:
            chao.update((y - 1, y, y + 1))

    corpo = [y for y in range(h) if por_linha[y] >= MIN_PIXELS_LINHA and y not in chao]
    if not corpo:
        raise ValueError(MSG_NAO_ACHOU)
    topo = corpo[0]
    # Os pés são finos (poucos pixels por linha). A base é a última linha do trecho contínuo
    # que começa no topo: a busca para no primeiro vazio, e as pedrinhas do chão ficam
    # separadas dos pés por linhas vazias.
    pes = topo
    vazias = 0
    for y in range(topo, h):
        if por_linha[y] >= 2:
            pes = y
            vazias = 0
        else:
            vazias += 1
            if vazias > 1:
                break

    altura_px = pes - topo + 1
    if abs(altura_px / (ALTURA_DINO * e) - 1) > AJUSTE_MAXIMO:
        raise ValueError(MSG_NAO_ACHOU)

    # A frente é a coluna mais à direita da cabeça (topo do corpo)
    frente = 0
    for y in range(topo, topo + max(1, round(altura_px * 0.45))):
        for x in range(w - 1, frente, -1):
            if pix[x, y]:
                frente = x
                break
    if frente == 0:
        raise ValueError(MSG_NAO_ACHOU)
    return (y0 + topo, y0 + pes + 1, x0 + frente + 1)


def montar_calibracao(topo_y: int, pe_y: int, frente_x: int, origem: dict, tamanho: dict) -> dict:
    altura_px = pe_y - topo_y
    if altura_px < 30:
        raise ValueError("O topo da cabeça e a base dos pés ficaram muito perto. Calibre de novo.")
    escala = altura_px / ALTURA_DINO
    if not ESCALA_MINIMA <= escala <= ESCALA_MAXIMA:
        raise ValueError("A escala ficou fora do esperado. Calibre de novo, com mais cuidado.")
    return {
        "x": round(frente_x - FRENTE_X * escala),
        "y": round(pe_y - PES_Y * escala),
        "largura": round(LARGURA_JOGO * escala),
        "altura": round(ALTURA_JOGO * escala),
        "escala": round(escala, 4),
        "origem": origem,
        "tamanho": tamanho,
    }


def calibrar_na_tela(cliques: dict, origem, tamanho) -> dict:
    """Refina os três cliques pelos pixels da tela, guarda a calibração e a referência."""
    topo = _ponto(cliques.get("topo"))
    pe = _ponto(cliques.get("pe"))
    frente = _ponto(cliques.get("frente"))
    origem = _ponto(origem)
    tamanho = _tamanho(tamanho)

    altura_px = pe["y"] - topo["y"]
    if altura_px < 30:
        raise ValueError("O topo da cabeça e a base dos pés ficaram muito perto. Clique um em cada ponta do dinossauro.")
    e0 = altura_px / ALTURA_DINO
    ox = frente["x"] - FRENTE_X * e0   # origem do canvas, aproximada
    oy = pe["y"] - PES_Y * e0

    # Captura uma área um pouco maior que o dinossauro para procurá-lo com folga
    area = {"x": round(ox + 30 * e0), "y": round(oy + 50 * e0),
            "largura": round(90 * e0), "altura": round(110 * e0)}
    cinza = capturar(area, colorido=False)
    topo_i, base_i, frente_i = localizar_dinossauro(cinza, ox - area["x"], oy - area["y"], e0)

    calibracao = montar_calibracao(area["y"] + topo_i, area["y"] + base_i, area["x"] + frente_i, origem, tamanho)
    salvar_calibracao(calibracao)
    salvar_referencia(calibracao)
    return calibracao


def recalibrar_para_janela(calibracao: dict | None, janela: dict | None) -> dict | None:
    """Acha o dinossauro de novo na janela atual, sem cliques do usuário.

    Usado quando o jogo mudou de tamanho (zoom, janela redimensionada) ou quando a imagem
    deixou de conferir. O jogo acompanha o tamanho da página, então a escala muda na mesma
    proporção e os pontos da calibração antiga são projetados para a janela nova. O
    dinossauro é medido de novo nos pixels. Se isso falhar, tenta sem mudar a escala.

    Devolve a calibração nova (já salva) ou None se não achou o dinossauro.
    """
    if calibracao is None or janela is None:
        return None
    escala_antiga = calibracao["largura"] / LARGURA_LOGICA
    origem, tamanho = calibracao["origem"], calibracao["tamanho"]
    rel_x = calibracao["x"] - origem["x"]
    rel_y = calibracao["y"] - origem["y"]
    proporcao = janela["w"] / tamanho["w"]
    candidatas = [proporcao, 1.0] if abs(proporcao - 1.0) > 0.01 else [1.0]
    for k in candidatas:
        e = escala_antiga * k
        x0 = janela["x"] + rel_x * k
        y0 = janela["y"] + rel_y * k
        pe_y = y0 + 140 * e
        cliques = {
            "topo": {"x": round(x0 + 85 * e), "y": round(pe_y - 47 * e)},
            "pe": {"x": round(x0 + 70 * e), "y": round(pe_y)},
            "frente": {"x": round(x0 + 94 * e), "y": round(y0 + 100 * e)},
        }
        try:
            return calibrar_na_tela(cliques, {"x": janela["x"], "y": janela["y"]},
                                    {"w": janela["w"], "h": janela["h"]})
        except Exception:   # não achou o dinossauro nesta escala, ou a captura falhou
            continue
    return None
