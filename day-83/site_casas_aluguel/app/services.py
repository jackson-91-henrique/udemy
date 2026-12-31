"""Regras de negócio: processamento de fotos, buscas e apoio às rotas."""
import os
import uuid

from flask import current_app, g
from flask_login import current_user
from PIL import Image, ImageOps
from sqlalchemy import or_, select

from .extensions import db
from .models import Casa, Favorito

# Ordenações aceitas na busca (chave do parâmetro -> critério SQL)
ORDENACOES = {
    "recentes": (Casa.criado_em.desc(), Casa.id.desc()),
    "menor_preco": (Casa.valor_aluguel.asc(), Casa.id.desc()),
    "maior_preco": (Casa.valor_aluguel.desc(), Casa.id.desc()),
}


class ErroFoto(Exception):
    """Erro com mensagem amigável para mostrar ao usuário."""


def _extensao_permitida(nome):
    return "." in nome and nome.rsplit(".", 1)[1].lower() in current_app.config["EXTENSOES_IMAGEM"]


def salvar_imagem(arquivo, pasta, tamanho=(1600, 1200), quadrado=False):
    """Valida, redimensiona e salva a imagem como JPEG.

    Ao reescrever o arquivo, os metadados (EXIF, como GPS da câmera) são removidos.
    Retorna o nome do arquivo salvo.
    """
    nome_original = arquivo.filename or ""
    if not _extensao_permitida(nome_original):
        raise ErroFoto(f"O arquivo '{nome_original}' não é uma imagem aceita (use PNG, JPG ou WEBP).")

    fluxo = arquivo.stream
    fluxo.seek(0, os.SEEK_END)
    tamanho_bytes = fluxo.tell()
    fluxo.seek(0)
    if tamanho_bytes > current_app.config["MAX_FOTO_BYTES"]:
        raise ErroFoto(f"O arquivo '{nome_original}' passa de 5 MB.")

    try:
        imagem = Image.open(fluxo)
        imagem.verify()  # confere se o arquivo não está corrompido
        fluxo.seek(0)
        imagem = Image.open(fluxo)
        imagem = ImageOps.exif_transpose(imagem).convert("RGB")
    except Exception as erro:
        raise ErroFoto(f"Não consegui ler a imagem '{nome_original}'. Ela pode estar corrompida.") from erro

    if quadrado:
        imagem = ImageOps.fit(imagem, tamanho, Image.LANCZOS)
    else:
        imagem.thumbnail(tamanho, Image.LANCZOS)

    os.makedirs(pasta, exist_ok=True)
    nome = f"{uuid.uuid4().hex}.jpg"
    imagem.save(os.path.join(pasta, nome), format="JPEG", quality=85, optimize=True)
    return nome


def processar_fotos(arquivos, ja_existentes=0):
    """Salva as fotos enviadas de uma casa. Retorna os caminhos relativos (ex.: 'casas/abc.jpg')."""
    enviados = [a for a in arquivos if a and a.filename]
    if not enviados:
        return []

    limite = current_app.config["MAX_FOTOS_POR_CASA"]
    if ja_existentes + len(enviados) > limite:
        raise ErroFoto(f"Cada casa aceita no máximo {limite} fotos. Remova alguma antes de enviar outras.")

    pasta = current_app.config["PASTA_FOTOS_CASAS"]
    salvos = []
    try:
        for arquivo in enviados:
            salvos.append(salvar_imagem(arquivo, pasta))
    except ErroFoto:
        # Se uma foto falhar, apaga as que já foram gravadas (tudo ou nada)
        for nome in salvos:
            apagar_arquivo(os.path.join(pasta, nome))
        raise
    return [f"casas/{nome}" for nome in salvos]


def apagar_arquivo(caminho):
    try:
        os.remove(caminho)
    except OSError:
        pass


def apagar_foto(relativo):
    apagar_arquivo(os.path.join(current_app.config["PASTA_FOTOS"], relativo))


def ler_filtros(args):
    """Lê e valida os parâmetros da busca. Valores inválidos viram o padrão."""

    def inteiro(nome):
        bruto = (args.get(nome) or "").strip()
        return int(bruto) if bruto.isdigit() else None

    def escolha(nome, opcoes, padrao):
        valor = args.get(nome, padrao)
        return valor if valor in opcoes else padrao

    return {
        "modo": escolha("modo", ("todas", "bairro", "valor"), "todas"),
        "bairro": (args.get("bairro") or "").strip()[:100],
        "preco_min": inteiro("preco_min"),
        "preco_max": inteiro("preco_max"),
        "quartos": inteiro("quartos"),
        "status": escolha("status", ("todas", "disponivel", "alugada"), "todas"),
        "ordem": escolha("ordem", tuple(ORDENACOES), "recentes"),
        "pagina": max(inteiro("pagina") or 1, 1),
    }


def consulta_casas(filtros):
    """Monta o SELECT das casas de acordo com os filtros da busca."""
    consulta = select(Casa)

    if filtros["bairro"]:
        termo = filtros["bairro"]
        consulta = consulta.where(
            or_(
                Casa.bairro.icontains(termo, autoescape=True),
                Casa.localizacao.icontains(termo, autoescape=True),
            )
        )
    if filtros["preco_min"] is not None:
        consulta = consulta.where(Casa.valor_aluguel >= filtros["preco_min"])
    if filtros["preco_max"] is not None:
        consulta = consulta.where(Casa.valor_aluguel <= filtros["preco_max"])
    if filtros["quartos"]:
        consulta = consulta.where(Casa.quartos >= filtros["quartos"])
    if filtros["status"] != "todas":
        consulta = consulta.where(Casa.status == filtros["status"])

    return consulta.order_by(*ORDENACOES[filtros["ordem"]])


def buscar_bairros(termo, limite=10):
    """Lista de bairros para o autocompletar (usada pela API)."""
    termo = (termo or "").strip()
    consulta = select(Casa.bairro).where(Casa.bairro.is_not(None))
    if termo:
        consulta = consulta.where(Casa.bairro.icontains(termo, autoescape=True))
    consulta = consulta.distinct().order_by(Casa.bairro).limit(limite)
    return list(db.session.scalars(consulta))


def obter_favoritos_ids():
    """IDs das casas favoritas do usuário logado. Guardado em g para não repetir a consulta."""
    if "favoritos_ids" not in g:
        if current_user.is_authenticated:
            g.favoritos_ids = set(
                db.session.scalars(
                    select(Favorito.casa_id).where(Favorito.usuario_id == current_user.id)
                ).all()
            )
        else:
            g.favoritos_ids = set()
    return g.favoritos_ids
