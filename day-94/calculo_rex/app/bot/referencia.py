"""Imagem de referência: um recorte da cabeça e do corpo do dinossauro, guardado na calibração.

Antes de ligar o bot e ao fim de cada partida, o bot compara a tela com esse recorte.
Pequenos deslocamentos (poucos pixels) são corrigidos automaticamente. Se o layout do
jogo mudou de verdade (rolagem interna, tema claro/escuro), a comparação falha e o bot
pede nova calibração em vez de jogar às cegas.
"""
from PIL import Image, ImageChops, ImageFilter, ImageStat

from ..config import INSTANCE_DIR
from .captura import capturar
from .parametros import ALTURA_LOGICA, LARGURA_LOGICA

REFERENCIA_PATH = INSTANCE_DIR / "referencia.png"
REGIAO_LOGICA = (46, 88, 100, 116)   # x0, y0, x1, y1 no canvas: cabeça e corpo, sem as pernas
LIMIAR_TOM = 60                      # diferença de tom que conta como pixel mudado
LIMITE_DIFERENCA = 0.10              # fração máxima de pixels mudados para ser a mesma tela
RAIO_BUSCA = 6                       # deslocamento máximo (px) que é considerado ajuste


def regiao_da_calibracao(calibracao: dict) -> dict:
    ex = calibracao["largura"] / LARGURA_LOGICA
    ey = calibracao["altura"] / ALTURA_LOGICA
    x0, y0, x1, y1 = REGIAO_LOGICA
    return {
        "x": calibracao["x"] + round(x0 * ex),
        "y": calibracao["y"] + round(y0 * ey),
        "largura": round((x1 - x0) * ex),
        "altura": round((y1 - y0) * ey),
    }


def _fundo(imagem: Image.Image) -> int:
    histograma = imagem.histogram()
    return histograma.index(max(histograma))


def _objetos(imagem: Image.Image, fundo: int) -> Image.Image:
    return imagem.point([255 if abs(tom - fundo) > LIMIAR_TOM else 0 for tom in range(256)])


def comparar(a: Image.Image, b: Image.Image) -> tuple[float | None, float | None]:
    """Devolve (diferença tolerante, diferença exata), de 0 a 1; (None, None) se não dá para comparar.

    Compara o dinossauro, não as cores: cada imagem é separada do próprio fundo, então o
    mesmo dinossauro em fundo claro e em fundo escuro (o jogo inverte as cores) dá diferença zero.
    A tolerante aceita 1 pixel de folga nas bordas, então um contorno que anda 1 pixel, ou um
    detalhe pequeno como os olhos de Game Over, não vira tela diferente. A exata escolhe o
    deslocamento certo. (None, None) quando uma das imagens não tem nenhum objeto para comparar,
    ou seja, a tela está ilegível agora (por exemplo, no meio da troca de cores).
    """
    if a.size != b.size:
        return 1.0, 1.0
    a, b = a.convert("L"), b.convert("L")
    fundo_a, fundo_b = _fundo(a), _fundo(b)
    objeto_a, objeto_b = _objetos(a, fundo_a), _objetos(b, fundo_b)
    if objeto_a.getextrema()[1] == 0 or objeto_b.getextrema()[1] == 0:
        return None, None
    exata = ImageChops.lighter(ImageChops.subtract(objeto_a, objeto_b), ImageChops.subtract(objeto_b, objeto_a))
    perto_a = objeto_a.filter(ImageFilter.MaxFilter(3))
    perto_b = objeto_b.filter(ImageFilter.MaxFilter(3))
    tolerante = ImageChops.lighter(ImageChops.subtract(objeto_a, perto_b), ImageChops.subtract(objeto_b, perto_a))
    return (ImageStat.Stat(tolerante).mean[0] / 255, ImageStat.Stat(exata).mean[0] / 255)


def fracao_diferente(a: Image.Image, b: Image.Image) -> float | None:
    """Fração da área em que o dinossauro está em um lugar e não no outro (tolerante a 1 px)."""
    return comparar(a, b)[0]


def salvar_referencia(calibracao: dict) -> None:
    REFERENCIA_PATH.parent.mkdir(parents=True, exist_ok=True)
    capturar(regiao_da_calibracao(calibracao), colorido=False).save(REFERENCIA_PATH)


def carregar_referencia() -> Image.Image | None:
    if not REFERENCIA_PATH.exists():
        return None
    with Image.open(REFERENCIA_PATH) as arquivo:
        return arquivo.convert("L")


def alinhar_referencia(calibracao: dict | None) -> dict | None:
    """Procura a referência na tela, com até RAIO_BUSCA pixels de folga para cada lado.

    Devolve {"ok", "dx", "dy", "diferenca"}: ok indica que a tela confere; dx e dy são o
    ajuste que a área de captura precisa receber. None se não há calibração ou referência.
    """
    referencia = carregar_referencia()
    if calibracao is None or referencia is None:
        return None
    regiao = regiao_da_calibracao(calibracao)
    m = RAIO_BUSCA
    ampliada = {"x": regiao["x"] - m, "y": regiao["y"] - m,
                "largura": regiao["largura"] + 2 * m, "altura": regiao["altura"] + 2 * m}
    tela = capturar(ampliada, colorido=False)
    w, h = referencia.size
    melhor = None   # (dx, dy, tolerante, exata): escolhe pela exata, confere pela tolerante
    for dy in range(-m, m + 1):
        for dx in range(-m, m + 1):
            recorte = tela.crop((m + dx, m + dy, m + dx + w, m + dy + h))
            tolerante, exata = comparar(referencia, recorte)
            if tolerante is None:
                # Tela ilegível agora: não dá para conferir, e isso não é o layout ter mudado
                return {"ok": None, "dx": 0, "dy": 0, "diferenca": None}
            if melhor is None or exata < melhor[3]:
                melhor = (dx, dy, tolerante, exata)
    dx, dy, tolerante, _ = melhor
    return {"ok": tolerante <= LIMITE_DIFERENCA, "dx": dx, "dy": dy, "diferenca": round(tolerante, 4)}


def invalidar_referencia() -> None:
    REFERENCIA_PATH.unlink(missing_ok=True)
