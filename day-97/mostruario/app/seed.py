"""Lugares e fotos de exemplo. Os arquivos ficam em app/static/fotos/<slug>.svg.

Para usar fotos reais, coloque seus arquivos em app/static/fotos/ e ajuste o
campo `image` em popular_banco_se_vazio(). Depois apague instance/mostruario.db
para que os dados sejam recriados.
"""
from sqlalchemy import select

from .extensions import db
from .models import Photo, Place

LUGARES = [
    {
        "slug": "chapada-diamantina",
        "name": "Chapada Diamantina",
        "state": "Bahia",
        "description": "Serras de arenito, cânions e cachoeiras no interior da Bahia.",
    },
    {
        "slug": "lencois-maranhenses",
        "name": "Lençóis Maranhenses",
        "state": "Maranhão",
        "description": "Dunas de areia branca que se enchem de lagoas de água doce na estação chuvosa.",
    },
    {
        "slug": "serra-da-mantiqueira",
        "name": "Serra da Mantiqueira",
        "state": "Minas Gerais",
        "description": "Campos de altitude, neblina e florestas de araucárias.",
    },
    {
        "slug": "fiordes-noruegueses",
        "name": "Fiordes Noruegueses",
        "state": "Noruega",
        "description": "Paredões de rocha, águas profundas e cascatas que caem do alto.",
    },
]

FOTOS = [
    {
        "slug": "vale-do-pati-amanhecer",
        "title": "Vale do Pati ao amanhecer",
        "place": "chapada-diamantina",
        "price_cents": 8990,
        "featured": True,
        "description": "A luz do amanhecer desenha os paredões do Vale do Pati, um dos cenários mais preservados da Chapada Diamantina.",
    },
    {
        "slug": "cachoeira-da-fumaca",
        "title": "Cachoeira da Fumaça",
        "place": "chapada-diamantina",
        "price_cents": 10990,
        "featured": False,
        "description": "A água se desfaz em névoa antes de chegar ao vale, cercada por rocha escura e vegetação densa.",
    },
    {
        "slug": "dunas-entardecer",
        "title": "Dunas ao entardecer",
        "place": "lencois-maranhenses",
        "price_cents": 7990,
        "featured": True,
        "description": "Dunas em tons de laranja e vinho, registradas no fim da tarde, quando as sombras destacam o relevo.",
    },
    {
        "slug": "lagoas-azuis",
        "title": "Lagoas azuis após a chuva",
        "place": "lencois-maranhenses",
        "price_cents": 9990,
        "featured": False,
        "description": "Lagoas de água doce entre dunas de areia branca, formadas durante a estação chuvosa.",
    },
    {
        "slug": "campos-de-altitude",
        "title": "Campos de altitude no inverno",
        "place": "serra-da-mantiqueira",
        "price_cents": 8490,
        "featured": False,
        "description": "Campos gerais cobertos por neblina nas primeiras horas da manhã de inverno.",
    },
    {
        "slug": "mata-de-araucarias",
        "title": "Mata de araucárias",
        "place": "serra-da-mantiqueira",
        "price_cents": 7490,
        "featured": False,
        "description": "Araucárias centenárias em meio à Mata Atlântica, com a luz filtrada pelas copas.",
    },
    {
        "slug": "geiranger-por-do-sol",
        "title": "Geiranger ao pôr do sol",
        "place": "fiordes-noruegueses",
        "price_cents": 13990,
        "featured": True,
        "description": "O fiorde de Geiranger ao pôr do sol, com as águas profundas refletindo o céu.",
    },
    {
        "slug": "aurora-boreal",
        "title": "Aurora boreal sobre o fiorde",
        "place": "fiordes-noruegueses",
        "price_cents": 15990,
        "featured": False,
        "description": "Aurora verde e violeta sobre o fiorde, em uma noite de céu limpo e frio.",
    },
]


def popular_banco_se_vazio() -> None:
    """Cria lugares e fotos de exemplo somente quando o banco ainda está vazio."""
    if db.session.scalar(select(Photo.id).limit(1)) is not None:
        return

    lugares = {}
    for dados in LUGARES:
        lugar = Place(**dados)
        db.session.add(lugar)
        lugares[dados["slug"]] = lugar

    for dados in FOTOS:
        db.session.add(
            Photo(
                slug=dados["slug"],
                title=dados["title"],
                description=dados["description"],
                image=f"fotos/{dados['slug']}.svg",
                price_cents=dados["price_cents"],
                featured=dados["featured"],
                place=lugares[dados["place"]],
            )
        )
    db.session.commit()
