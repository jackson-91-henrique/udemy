"""Funções auxiliares puras (não dependem do banco nem da requisição)."""
import re
from urllib.parse import quote_plus


def somente_digitos(texto):
    return re.sub(r"\D", "", texto or "")


def formatar_moeda(valor):
    """1500 -> 'R$ 1.500'"""
    if valor is None:
        return "—"
    return "R$ " + f"{valor:,.0f}".replace(",", ".")


def formatar_telefone(numero):
    """'31999990000' -> '(31) 99999-0000'"""
    digitos = somente_digitos(numero)
    if len(digitos) == 11:
        return f"({digitos[:2]}) {digitos[2:7]}-{digitos[7:]}"
    if len(digitos) == 10:
        return f"({digitos[:2]}) {digitos[2:6]}-{digitos[6:]}"
    return numero or ""


def link_whatsapp(numero):
    digitos = somente_digitos(numero)
    if len(digitos) in (10, 11):
        return f"https://wa.me/55{digitos}"
    return None


def link_mapa(*partes):
    texto = ", ".join(p.strip() for p in partes if p and p.strip())
    if not texto:
        return None
    return f"https://www.google.com/maps/search/?api=1&query={quote_plus(texto)}"


def url_segura(destino):
    """Aceita só caminhos internos (evita redirecionar para sites externos)."""
    if not destino:
        return None
    if not destino.startswith("/") or destino.startswith("//") or "\\" in destino:
        return None
    return destino


def sim_nao(valor):
    """Texto para exibir: True -> 'Sim', False -> 'Não', None -> 'Não informado'."""
    if valor is None:
        return "Não informado"
    return "Sim" if valor else "Não"


def sim_nao_para_bool(valor):
    """Formulário ('sim', 'nao', '') -> banco (True, False, None)."""
    return {"sim": True, "nao": False}.get(valor)


def bool_para_sim_nao(valor):
    """Banco (True, False, None) -> formulário ('sim', 'nao', '')."""
    if valor is None:
        return ""
    return "sim" if valor else "nao"
