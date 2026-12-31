"""Cadastro das fotos à venda (usado pelo gerenciar_catalogo.py)."""
import re
import shutil
import unicodedata
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Optional

from flask import current_app
from sqlalchemy import select

from .extensions import db
from .models import Photo, Place

EXTENSOES = (".jpg", ".jpeg", ".png", ".webp", ".svg")


def slugify(texto: str) -> str:
    base = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii").lower()
    base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")
    if not base:
        raise ValueError("o texto precisa ter letras ou números.")
    return base


def preco_para_centavos(texto: str) -> int:
    """Aceita '89,90', '89.90', '89' e 'R$ 1.299,90'. Devolve centavos (8990)."""
    limpo = (texto or "").strip().replace("R$", "").replace(" ", "")
    if "," in limpo:
        limpo = limpo.replace(".", "").replace(",", ".")
    try:
        valor = Decimal(limpo).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise ValueError(f"preço inválido: '{texto}'. Use, por exemplo, 89,90.")
    centavos = int(valor * 100)
    if centavos <= 0:
        raise ValueError("o preço precisa ser maior que zero.")
    return centavos


def _slug_livre(base: str) -> str:
    slug, n = base, 2
    while db.session.scalar(select(Photo.id).where(Photo.slug == slug)) is not None:
        slug = f"{base}-{n}"
        n += 1
    return slug


def _slug_lugar_livre(base: str) -> str:
    slug, n = base, 2
    while db.session.scalar(select(Place.id).where(Place.slug == slug)) is not None:
        slug = f"{base}-{n}"
        n += 1
    return slug


def adicionar_foto(
    titulo: str,
    lugar_nome: str,
    estado: str,
    preco_texto: str,
    arquivo_origem,
    destaque: bool = False,
    descricao: str = "",
    pasta_destino: Optional[Path] = None,
) -> Photo:
    """Copia a imagem para app/static/fotos e grava a foto no banco. Precisa de contexto da aplicação."""
    origem = Path(arquivo_origem)
    if not origem.is_file():
        raise FileNotFoundError(f"arquivo não encontrado: {origem}")
    extensao = origem.suffix.lower()
    if extensao not in EXTENSOES:
        aceitos = ", ".join(EXTENSOES)
        raise ValueError(f"formato '{extensao or 'sem extensão'}' não aceito. Use: {aceitos}")
    if not titulo.strip():
        raise ValueError("o título não pode ficar vazio.")
    if not lugar_nome.strip() or not estado.strip():
        raise ValueError("informe o lugar e o estado.")

    preco = preco_para_centavos(preco_texto)
    slug = _slug_livre(slugify(titulo))
    pasta = Path(pasta_destino) if pasta_destino else Path(current_app.static_folder) / "fotos"
    pasta.mkdir(parents=True, exist_ok=True)
    nome_arquivo = f"{slug}{extensao}"
    shutil.copyfile(origem, pasta / nome_arquivo)

    lugar = db.session.scalar(select(Place).where(Place.name == lugar_nome.strip()))
    if lugar is None:
        lugar = Place(
            name=lugar_nome.strip(),
            slug=_slug_lugar_livre(slugify(lugar_nome)),
            state=estado.strip(),
            description="",
        )
        db.session.add(lugar)
        db.session.flush()

    foto = Photo(
        title=titulo.strip(),
        slug=slug,
        description=descricao.strip(),
        image=f"fotos/{nome_arquivo}",
        price_cents=preco,
        featured=destaque,
        place=lugar,
    )
    db.session.add(foto)
    db.session.commit()
    return foto
