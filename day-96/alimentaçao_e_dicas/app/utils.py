"""Funções auxiliares usadas pelo site, pelo PDF e pelo e-mail."""
import re
import unicodedata

ATRIBUICAO_OFF = (
    "Dados nutricionais: Open Food Facts (licença ODbL) - https://world.openfoodfacts.org"
)
ATRIBUICAO_USDA = (
    "Dados nutricionais: USDA FoodData Central (domínio público) - https://fdc.nal.usda.gov"
)

# Código de barras: só dígitos, de 4 a 14 caracteres
CODIGO_RE = re.compile(r"[0-9]{4,14}")
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def formatar_numero(valor, casas=1, unidade=""):
    """Formata número no padrão brasileiro (vírgula decimal). Ex.: 12.5 -> '12,5 g'."""
    if valor is None:
        return "—"
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return "—"
    texto = f"{numero:.{casas}f}".replace(".", ",")
    return f"{texto} {unidade}".strip()


def slugify(texto):
    """Transforma um texto em nome de arquivo simples. Ex.: 'Pão integral' -> 'pao-integral'."""
    sem_acento = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii")
    limpo = re.sub(r"[^a-zA-Z0-9]+", "-", sem_acento).strip("-").lower()
    return limpo or "alimento"


def normalizar_texto(texto):
    """Minúsculas, sem acento e com espaços no lugar de pontuação. Ex.: 'Limão-Taiti' -> 'limao taiti'."""
    sem_acento = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", sem_acento.lower()).split())


def atribuicao_para(produto):
    """Texto de atribuição da fonte do alimento (Open Food Facts ou USDA)."""
    return ATRIBUICAO_USDA if produto.get("fonte") == "usda" else ATRIBUICAO_OFF


def rotulo_codigo(produto):
    """Nome do código do alimento: código de barras (OFF) ou número FDC (USDA)."""
    return "Número FDC" if produto.get("fonte") == "usda" else "Código de barras"


def email_valido(email):
    return bool(email) and len(email) <= 254 and EMAIL_RE.fullmatch(email) is not None
