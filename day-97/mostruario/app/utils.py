from datetime import timezone
from urllib.parse import urlparse
from zoneinfo import ZoneInfo


def formatar_datahora(valor, fuso: str) -> str:
    """Mostra a data no fuso do site. O banco guarda em UTC; valor sem fuso é tratado como UTC."""
    if valor is None:
        return ""
    if valor.tzinfo is None:
        valor = valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(ZoneInfo(fuso)).strftime("%d/%m/%Y, %H:%M")


def format_brl(cents: int) -> str:
    """Formata centavos como moeda brasileira. Exemplo: 8990 vira 'R$ 89,90'."""
    texto = f"{cents / 100:,.2f}"
    texto = texto.replace(",", "_").replace(".", ",").replace("_", ".")
    return f"R$ {texto}"


def is_safe_next(target) -> bool:
    """Aceita apenas caminhos internos do site, evitando redirecionar para outros domínios."""
    if not target or not isinstance(target, str):
        return False
    if target.startswith(("//", "/\\")):
        return False
    parsed = urlparse(target)
    return target.startswith("/") and not parsed.scheme and not parsed.netloc
