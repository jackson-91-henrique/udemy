"""Fotos dos alimentos in natura.

Ordem de escolha da imagem:
1. Foto própria em static/fotos/<identificador>.jpg (também .jpeg, .png ou .webp), se existir.
2. Foto livre da Wikimedia Commons, encontrada pela API e guardada em cache.
   Cada foto vem com autor e licença, e a página do alimento mostra esses créditos.
3. Ilustração simples gerada pelo site (SVG com um emoji), quando nenhuma das anteriores funciona.

Se a Commons falhar, o site espera alguns minutos antes de tentar de novo, para não travar as páginas.
"""
import html
import re
import threading
import time
from xml.sax.saxutils import escape

from app.api.base import ApiError, ClienteApi
from app.config import BASE_DIR

# Nome usado para guardar o serviço em app.extensions
EXTENSAO_FOTOS = "fotos"

COMMONS_URL = "https://commons.wikimedia.org"
PASTA_FOTOS = BASE_DIR / "static" / "fotos"
EXTENSOES_FOTO = ("jpg", "jpeg", "png", "webp")
TIPOS_ACEITOS = ("image/jpeg", "image/png", "image/webp")
PAUSA_APOS_FALHA = 600  # segundos sem consultar a Commons depois de uma falha


def arquivo_foto_local(identificador):
    """Nome do arquivo de foto própria, se existir em static/fotos. Senão, None."""
    for extensao in EXTENSOES_FOTO:
        nome = f"{identificador}.{extensao}"
        if (PASTA_FOTOS / nome).is_file():
            return nome
    return None


class FotoService(ClienteApi):
    """Procura fotos livres na Wikimedia Commons."""

    def __init__(self, user_agent="AlimentacaoEDicas/1.0 (projeto de estudo)", timeout=10.0,
                 cache_segundos=604800, session=None):
        super().__init__(
            COMMONS_URL,
            headers={"User-Agent": user_agent, "Accept": "application/json"},
            timeout=timeout,
            cache_segundos=cache_segundos,
            session=session,
        )
        self._trava = threading.Lock()
        self._pausa_ate = 0.0

    def buscar_foto(self, termo):
        """Devolve {url, pagina, autor, licenca} de uma foto para o termo, ou None."""
        if not termo or time.monotonic() < self._pausa_ate:
            return None

        parametros = {
            "action": "query",
            "format": "json",
            "formatversion": 2,
            "generator": "search",
            "gsrsearch": termo,
            "gsrnamespace": 6,  # arquivos de imagem
            "gsrlimit": 5,
            "prop": "imageinfo",
            "iiprop": "url|mime|extmetadata",
            "iiurlwidth": 640,
        }
        # Uma consulta por vez: evita rajadas de pedidos quando a página carrega muitas fotos
        with self._trava:
            try:
                dados = self._obter("/w/api.php", parametros) or {}
            except ApiError:
                self._pausa_ate = time.monotonic() + PAUSA_APOS_FALHA
                return None
        return escolher_foto(dados)


def escolher_foto(dados):
    """Escolhe a primeira imagem aceitável da resposta da Commons (na ordem de relevância)."""
    paginas = (dados.get("query") or {}).get("pages") or []
    if isinstance(paginas, dict):
        paginas = list(paginas.values())
    paginas = sorted((p for p in paginas if isinstance(p, dict)), key=lambda p: p.get("index", 0))

    for pagina in paginas:
        for info in pagina.get("imageinfo") or []:
            if info.get("mime") in TIPOS_ACEITOS and info.get("thumburl"):
                meta = info.get("extmetadata") or {}
                return {
                    "url": info["thumburl"],
                    "pagina": info.get("descriptionurl") or "",
                    "autor": _texto_metadado(meta, "Artist"),
                    "licenca": _texto_metadado(meta, "LicenseShortName"),
                }
    return None


def _texto_metadado(meta, chave):
    """Limpa o HTML que a Commons usa em autor e licença. Ex.: '<a href=...>Fulano</a>' -> 'Fulano'."""
    valor = (meta.get(chave) or {}).get("value", "")
    sem_tags = re.sub(r"<[^>]+>", "", str(valor))
    return " ".join(html.unescape(sem_tags).split())


def ilustracao_svg(nome, emoji):
    """Ilustração de reserva: um emoji grande com o nome do alimento."""
    nome_seguro = escape(nome, {'"': "&quot;"})
    emoji_seguro = escape(emoji)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300" role="img" '
        f'aria-label="{nome_seguro}">'
        '<rect width="400" height="300" fill="#f0fdf4"/>'
        f'<text x="200" y="150" font-size="110" text-anchor="middle" dominant-baseline="middle">{emoji_seguro}</text>'
        f'<text x="200" y="262" font-size="26" font-family="Arial, sans-serif" text-anchor="middle" fill="#14532d">{nome_seguro}</text>'
        "</svg>"
    )
