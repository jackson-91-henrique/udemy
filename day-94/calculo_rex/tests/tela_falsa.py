"""Uma tela falsa com o dinossauro em repouso, para testar a calibração sem jogo de verdade."""
from PIL import Image, ImageDraw

FUNDO = 247
TINTA = 83


def criar_tela(ox: float, oy: float, escala: float, largura: int = 900, altura: int = 500,
                deslocamento_y: float = 0) -> Image.Image:
    """Desenha o dinossauro com a origem do canvas em (ox, oy) e 1 unidade = escala pixels.

    deslocamento_y simula a página rolada: tudo é desenhado mais para cima.
    """
    imagem = Image.new("L", (largura, altura), FUNDO)
    d = ImageDraw.Draw(imagem)

    def ret(x0, y0, x1, y1):
        d.rectangle((ox + x0 * escala, oy - deslocamento_y + y0 * escala,
                     ox + x1 * escala - 1, oy - deslocamento_y + y1 * escala - 1), fill=TINTA)

    ret(0, 133, 600, 135)     # linha do chão
    ret(50, 102, 86, 126)     # corpo
    ret(76, 93, 94, 108)      # cabeça (a frente é x=94)
    ret(60, 126, 66, 140)     # perna
    ret(74, 126, 80, 140)     # perna
    return imagem


def captura_de(imagem: Image.Image):
    """Função que imita capturar(area, colorido): recorta a tela falsa."""
    def capturar(area, colorido=False):
        x, y, l, a = area["x"], area["y"], area["largura"], area["altura"]
        recorte = imagem.crop((x, y, x + l, y + a))
        return recorte if colorido else recorte.convert("L")
    return capturar
