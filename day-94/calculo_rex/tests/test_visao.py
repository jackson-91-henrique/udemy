"""Testes da visão: quadros sintéticos com cactos, pterodáctilos e chão."""
import pytest
from PIL import Image, ImageDraw

from app.bot.parametros import Parametros
from app.bot.visao import ABAIXAR, IGNORAR, PULAR, analisar, desenhar_obstaculos, fracao_alterada

FUNDO, TINTA = 247, 83


def montar_quadro(escala=1, noturno=False, objetos=()):
    """Canvas do jogo com linha do chão, dinossauro em pé e os objetos (x0, y0, x1, y1), bordas inclusive."""
    fundo, tinta = (33, 172) if noturno else (FUNDO, TINTA)
    imagem = Image.new("L", (600 * escala, 150 * escala), fundo)
    desenho = ImageDraw.Draw(imagem)

    def retangulo(x0, y0, x1, y1):
        desenho.rectangle((x0 * escala, y0 * escala, x1 * escala - 1, y1 * escala - 1), fill=tinta)

    retangulo(0, 127, 600, 129)   # chão: linha contínua
    retangulo(50, 93, 94, 140)    # T-Rex em pé
    for objeto in objetos:
        retangulo(*objeto)
    return imagem


def tipos(obstaculos, p=None):
    p = p or Parametros()
    return [o.tipo(p) for o in obstaculos]


def test_chao_e_dino_nao_geram_obstaculo():
    assert analisar(montar_quadro(), Parametros()) == []


def test_linha_do_chao_nao_vira_obstaculo():
    imagem = Image.new("L", (600, 150), FUNDO)
    ImageDraw.Draw(imagem).rectangle((0, 120, 599, 121), fill=TINTA)
    assert analisar(imagem, Parametros()) == []


def test_cacto_pede_pulo_e_tem_borda_certa():
    obstaculos = analisar(montar_quadro(objetos=[(300, 90, 320, 139)]), Parametros())
    assert len(obstaculos) == 1
    assert obstaculos[0].x0 == pytest.approx(300, abs=1)
    assert obstaculos[0].x1 == pytest.approx(321, abs=1)
    assert obstaculos[0].base == pytest.approx(140, abs=1)
    assert tipos(obstaculos) == [PULAR]


def test_pterodactilo_na_altura_da_cabeca_pede_abaixar():
    obstaculos = analisar(montar_quadro(objetos=[(250, 75, 290, 114)]), Parametros())
    assert tipos(obstaculos) == [ABAIXAR]


def test_pterodactilo_alto_e_ignorado():
    obstaculos = analisar(montar_quadro(objetos=[(300, 50, 346, 89)]), Parametros())
    assert tipos(obstaculos) == [IGNORAR]


def test_pterodactilo_baixo_pede_pulo():
    obstaculos = analisar(montar_quadro(objetos=[(300, 100, 346, 139)]), Parametros())
    assert tipos(obstaculos) == [PULAR]


def test_pterodactilo_alto_nao_vira_pulo_mesmo_com_pedrinhas_no_chao():
    # Regressão: pedrinhas no chão, na mesma coluna, faziam um pterodáctilo alto parecer baixo
    imagem = montar_quadro(objetos=[(300, 50, 346, 89)])
    desenho = ImageDraw.Draw(imagem)
    desenho.rectangle((305, 133, 306, 134), fill=TINTA)
    desenho.rectangle((320, 136, 321, 137), fill=TINTA)
    obstaculos = analisar(imagem, Parametros())
    assert tipos(obstaculos) == [IGNORAR]


def test_cacto_grande_nao_e_partido_pela_linha_do_chao():
    # Regressão: a linha do chão cortava o cacto em duas partes
    obstaculos = analisar(montar_quadro(objetos=[(200, 90, 225, 139)]), Parametros())
    assert len(obstaculos) == 1
    assert obstaculos[0].topo == pytest.approx(90, abs=1)


def test_ignora_pontinhos_e_placar_do_topo():
    objetos = [(200, 120, 202, 121), (300, 10, 320, 30)]
    assert analisar(montar_quadro(objetos=objetos), Parametros()) == []


@pytest.mark.parametrize("escala", [1, 2])
def test_resultado_nao_depende_da_escala(escala):
    obstaculos = analisar(montar_quadro(escala, objetos=[(300, 90, 320, 139)]), Parametros())
    assert obstaculos[0].x0 == pytest.approx(300, abs=1)
    assert tipos(obstaculos) == [PULAR]


def test_modo_noturno_funciona_igual():
    obstaculos = analisar(montar_quadro(noturno=True, objetos=[(300, 90, 320, 139)]), Parametros())
    assert obstaculos[0].x0 == pytest.approx(300, abs=1)
    assert tipos(obstaculos) == [PULAR]


def test_obstaculo_que_entra_pela_direita_so_vale_quando_aparece_inteiro():
    # Cortado pela borda da visão (a borda do canvas, em 600): ainda está entrando, não vale
    obstaculos = analisar(montar_quadro(objetos=[(580, 90, 600, 139)]), Parametros())
    assert obstaculos == []


def test_obstaculo_inteiro_perto_da_borda_da_visao_ja_vale():
    # Com a visão até 600, um obstáculo inteiro em x=410..440 já entra no cálculo (antes não entrava)
    obstaculos = analisar(montar_quadro(objetos=[(410, 90, 440, 139)]), Parametros())
    assert len(obstaculos) == 1 and obstaculos[0].x0 == pytest.approx(410, abs=1)


def test_obstaculo_ja_visto_pela_frente_nao_tem_borda_esquerda():
    obstaculos = analisar(montar_quadro(objetos=[(90, 90, 110, 139)]), Parametros())
    assert obstaculos[0].x0 is None


def test_fracao_alterada():
    a = Image.new("L", (100, 100), 0)
    b = a.copy()
    assert fracao_alterada(a, b) == 0
    ImageDraw.Draw(b).rectangle((0, 0, 9, 9), fill=255)  # 100 pixels de 10 000
    assert fracao_alterada(a, b) == pytest.approx(0.01, abs=0.001)


def test_desenhar_obstaculos_mantem_o_tamanho():
    imagem = montar_quadro(2, objetos=[(300, 90, 320, 139)])
    p = Parametros()
    saida = desenhar_obstaculos(imagem, analisar(imagem, p), p)
    assert saida.size == imagem.size
    assert saida.mode == "RGB"


def test_faixa_visivel_com_chao_e_sem_chao():
    from app.bot.visao import faixa_visivel
    assert faixa_visivel(montar_quadro(), Parametros())
    assert not faixa_visivel(Image.new("L", (600, 150), FUNDO), Parametros())
