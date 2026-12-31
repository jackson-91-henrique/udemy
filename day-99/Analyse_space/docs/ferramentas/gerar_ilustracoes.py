"""Gera as ilustrações dos foguetes (SVG), a imagem de capa, o logo e o favicon.

As ilustrações são desenhos feitos por código, em proporção real entre altura e
diâmetro de cada modelo. Não são fotografias. Para usar fotos, troque os arquivos
de static/fotos/foguetes mantendo os nomes.

Uso, na pasta do projeto:
    python docs/ferramentas/gerar_ilustracoes.py

O favicon em .ico precisa da biblioteca Pillow (pip install pillow). Se ela não
estiver instalada, o script gera só os arquivos SVG e avisa sobre o favicon.
"""

import importlib.util
import random
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PASTA_FOTOS = RAIZ / "static" / "fotos" / "foguetes"
PASTA_IMG = RAIZ / "static" / "img"
PASTA_STATIC = RAIZ / "static"

# Carrega o catálogo direto do arquivo, sem importar o pacote app (que exige Flask).
_spec = importlib.util.spec_from_file_location("catalogo", RAIZ / "app" / "catalogo.py")
_catalogo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_catalogo)
MODELOS = _catalogo.MODELOS

COR_CORPO = "#E4EAF4"
COR_SOMBRA = "#8E9AB4"
COR_BOCAL = "#2B3650"
COR_BASE = "#2A3858"
COR_CHAMA = "#FF7A3D"


def f(valor):
    return f"{valor:.1f}"


def retangulo(x, y, largura, altura, preenchimento, raio=0.0):
    return (f'<rect x="{f(x)}" y="{f(y)}" width="{f(largura)}" height="{f(altura)}" '
            f'rx="{f(raio)}" fill="{preenchimento}"/>')


def poligono(pontos, preenchimento):
    texto = " ".join(f"{f(x)},{f(y)}" for x, y in pontos)
    return f'<polygon points="{texto}" fill="{preenchimento}"/>'


def gradiente_metal(id_, cor):
    return (
        f'<linearGradient id="{id_}" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{COR_SOMBRA}"/>'
        f'<stop offset="0.38" stop-color="{cor}"/>'
        f'<stop offset="0.72" stop-color="#FFFFFF"/>'
        f'<stop offset="1" stop-color="#6F7B96"/>'
        f'</linearGradient>'
    )


def grupo_foguete(modelo, uid, altura_px, base_y, cx):
    """Devolve (definições, desenho) de um foguete centrado em cx, com a base em base_y."""
    forma = modelo["forma"]
    escala = altura_px / modelo["altura_m"]
    largura = max(40.0, modelo["diametro_m"] * escala)
    acento = modelo["cor"]
    ponta_h = altura_px * forma.get("ponta_altura", 0.1)
    bocal_h = altura_px * 0.03
    topo = base_y - altura_px + ponta_h
    corpo_h = (base_y - bocal_h) - topo
    grad = f"g-{uid}"
    defs = [gradiente_metal(grad, COR_CORPO)]
    partes = []

    if forma.get("aletas"):
        base_aleta = base_y - bocal_h
        alcance = largura * 0.6
        for lado in (-1, 1):
            borda = cx + lado * largura / 2
            partes.append(poligono(
                [(borda, base_aleta - corpo_h * 0.3), (borda + lado * alcance, base_aleta), (borda, base_aleta)],
                COR_SOMBRA,
            ))

    lateral = forma.get("laterais")
    if lateral:
        bw = largura * lateral["largura"]
        bh = corpo_h * lateral["altura"]
        preenchimento = lateral.get("cor") or f"url(#{grad})"
        for lado in (-1, 1):
            centro = cx + lado * (largura / 2 + bw * 0.42)
            partes.append(retangulo(centro - bw / 2, base_y - bocal_h - bh, bw, bh, preenchimento, bw * 0.18))

    estagios = forma["estagios"]
    total = sum(e["altura"] for e in estagios)
    y = topo
    for etapa in estagios:
        altura_etapa = corpo_h * etapa["altura"] / total
        largura_etapa = largura * etapa.get("largura", 1.0)
        x = cx - largura_etapa / 2
        preenchimento = etapa.get("cor") or f"url(#{grad})"
        partes.append(retangulo(x, y, largura_etapa, altura_etapa, preenchimento))
        partes.append(retangulo(x, y, largura_etapa, max(3.0, altura_px * 0.005), acento))
        y += altura_etapa

    w0 = largura * estagios[0].get("largura", 1.0)
    x0, x1 = cx - w0 / 2, cx + w0 / 2
    if forma["ponta"] == "ogiva":
        caminho = (
            f"M{f(x0)},{f(topo)} C{f(x0)},{f(topo - ponta_h * 0.55)} {f(cx - w0 * 0.2)},{f(topo - ponta_h)} "
            f"{f(cx)},{f(topo - ponta_h)} C{f(cx + w0 * 0.2)},{f(topo - ponta_h)} {f(x1)},{f(topo - ponta_h * 0.55)} "
            f"{f(x1)},{f(topo)} Z"
        )
        partes.append(f'<path d="{caminho}" fill="url(#{grad})"/>')
    elif forma["ponta"] == "cone":
        partes.append(poligono([(x0, topo), (cx, topo - ponta_h), (x1, topo)], f"url(#{grad})"))

    if forma.get("orbitador"):
        orb_w = largura * 0.42
        orb_x = cx + largura / 2 - orb_w * 0.3
        orb_topo = topo + corpo_h * 0.22
        orb_base = base_y - bocal_h - corpo_h * 0.12
        partes.append(
            f'<path d="M{f(orb_x)},{f(orb_base)} L{f(orb_x)},{f(orb_topo + orb_w * 0.5)} '
            f'Q{f(orb_x + orb_w * 0.5)},{f(orb_topo - orb_w * 0.2)} {f(orb_x + orb_w)},{f(orb_topo + orb_w * 0.5)} '
            f'L{f(orb_x + orb_w)},{f(orb_base)} Z" fill="url(#{grad})"/>'
        )
        partes.append(poligono(
            [(orb_x - orb_w * 0.3, orb_base - corpo_h * 0.12), (orb_x + orb_w * 0.4, orb_base - corpo_h * 0.3),
             (orb_x + orb_w * 0.4, orb_base)],
            COR_SOMBRA,
        ))

    partes.append(poligono(
        [(cx - largura * 0.28, base_y - bocal_h), (cx + largura * 0.28, base_y - bocal_h),
         (cx + largura * 0.4, base_y), (cx - largura * 0.4, base_y)],
        COR_BOCAL,
    ))
    return defs, "".join(partes)


def svg_modelo(modelo):
    uid = modelo["slug"]
    defs, desenho = grupo_foguete(modelo, uid, 700, 800, 240)
    chao = f'<line x1="60" y1="801" x2="420" y2="801" stroke="{COR_BASE}" stroke-width="3" stroke-linecap="round"/>'
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 860" role="img" aria-labelledby="titulo-' + uid + '">'
        f'<title id="titulo-{uid}">Ilustração do foguete {modelo["nome"]}, em proporção real</title>'
        f'<defs>{"".join(defs)}</defs>{desenho}{chao}</svg>'
    )


def svg_capa():
    """Cena de lançamento para a página inicial: céu noturno, estrelas e um Falcon 9 subindo."""
    falcon = next(m for m in MODELOS if m["slug"] == "falcon-9")
    defs, desenho = grupo_foguete(falcon, "capa", 600, 760, 800)
    rnd = random.Random(7)
    estrelas = []
    for _ in range(190):
        x, y = rnd.uniform(0, 1600), rnd.uniform(0, 700)
        raio = rnd.choice([0.8, 1.0, 1.2, 1.6])
        opacidade = rnd.uniform(0.35, 0.95)
        estrelas.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{raio}" fill="#FFFFFF" opacity="{opacidade:.2f}"/>')
    fumaca = "".join(
        f'<circle cx="{800 + dx}" cy="{800 + dy}" r="{r}" fill="#C9D3E6" opacity="0.13" filter="url(#borrao)"/>'
        for dx, dy, r in [(-210, -10, 90), (210, -20, 100), (-120, 10, 70), (130, 8, 80), (0, 30, 120)]
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" role="img" aria-labelledby="titulo-capa">'
        '<title id="titulo-capa">Foguete subindo da plataforma de lançamento sob um céu noturno</title>'
        '<defs>'
        '<linearGradient id="ceu" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#05070D"/><stop offset="0.7" stop-color="#0C1A33"/>'
        '<stop offset="1" stop-color="#1B2B4D"/></linearGradient>'
        '<radialGradient id="chama-rad" cx="0.5" cy="0" r="0.8">'
        '<stop offset="0" stop-color="#FFF4D6"/><stop offset="0.25" stop-color="#FFB47F"/>'
        '<stop offset="0.6" stop-color="#FF7A3D" stop-opacity="0.8"/><stop offset="1" stop-color="#FF7A3D" stop-opacity="0"/>'
        '</radialGradient>'
        '<filter id="borrao" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="22"/></filter>'
        + "".join(defs) +
        '</defs>'
        '<rect width="1600" height="900" fill="url(#ceu)"/>'
        + "".join(estrelas) +
        '<ellipse cx="800" cy="760" rx="520" ry="90" fill="#FF7A3D" opacity="0.08" filter="url(#borrao)"/>'
        + fumaca +
        '<rect x="0" y="760" width="1600" height="140" fill="#070A12"/>'
        '<rect x="700" y="748" width="200" height="14" rx="3" fill="#1F2B47"/>'
        + desenho +
        '<ellipse cx="800" cy="800" rx="78" ry="150" fill="url(#chama-rad)"/>'
        '</svg>'
    )


def svg_logo():
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="Logo Analyse space">'
        '<rect width="64" height="64" rx="16" fill="#121B31"/>'
        '<path d="M26 20 Q32 4 38 20 Z" fill="#E8EEF8"/>'
        '<rect x="26" y="20" width="12" height="24" rx="2" fill="#E8EEF8"/>'
        '<circle cx="32" cy="28" r="3" fill="#7CB8FF"/>'
        '<path d="M26 36 L18 48 L26 45 Z" fill="#FF7A3D"/>'
        '<path d="M38 36 L46 48 L38 45 Z" fill="#FF7A3D"/>'
        '<path d="M28 44 Q32 60 36 44 Z" fill="#FFB47F"/>'
        '</svg>'
    )


def favicon(caminho):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return False
    tam = 256
    escala = tam / 64
    imagem = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    desenho = ImageDraw.Draw(imagem)

    def p(x, y):
        return (x * escala, y * escala)

    desenho.rounded_rectangle((0, 0, tam - 1, tam - 1), radius=16 * escala, fill=(18, 27, 49, 255))
    desenho.polygon([p(26, 20), p(32, 4), p(38, 20)], fill=(232, 238, 248, 255))
    desenho.rectangle((*p(26, 20), *p(38, 44)), fill=(232, 238, 248, 255))
    desenho.ellipse((*p(29, 25), *p(35, 31)), fill=(124, 184, 255, 255))
    desenho.polygon([p(26, 36), p(18, 48), p(26, 45)], fill=(255, 122, 61, 255))
    desenho.polygon([p(38, 36), p(46, 48), p(38, 45)], fill=(255, 122, 61, 255))
    desenho.polygon([p(28, 44), p(32, 60), p(36, 44)], fill=(255, 180, 127, 255))
    imagem.save(caminho, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (256, 256)])
    return True


def main():
    PASTA_FOTOS.mkdir(parents=True, exist_ok=True)
    PASTA_IMG.mkdir(parents=True, exist_ok=True)
    for modelo in MODELOS:
        (PASTA_FOTOS / f"{modelo['slug']}.svg").write_text(svg_modelo(modelo), encoding="utf-8")
        print("ilustração:", modelo["slug"])
    (PASTA_IMG / "hero-lancamento.svg").write_text(svg_capa(), encoding="utf-8")
    (PASTA_IMG / "logo.svg").write_text(svg_logo(), encoding="utf-8")
    if favicon(PASTA_STATIC / "favicon.ico"):
        print("favicon.ico gerado")
    else:
        print("aviso: Pillow não instalada; favicon.ico não foi gerado (pip install pillow)")
    print("capa, logo e favicon prontos")


if __name__ == "__main__":
    main()
