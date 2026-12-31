"""Paleta de cores e funções de cor puras (testáveis sem abrir janela)."""

from __future__ import annotations

from typing import Iterable

PALETA = {
    "fundo": "#0B1020",
    "superficie": "#141B2F",
    "editor": "#0F1628",
    "borda": "#27314D",
    "texto": "#E6EAF5",
    "suave": "#8D97B5",
    "destaque": "#7C8CFF",
    "destaque_claro": "#A5B0FF",
    "seguro": "#34D399",
    "seguro_fundo": "#0E2A24",
    "botao": "#1C2540",
    "botao_hover": "#2A3558",
    "piscada": "#DC2626",
}

# O alerta começa em vermelho claro e vai escurecendo até o vermelho profundo.
ALERTA_CLARO = "#FECACA"
ALERTA_ESCURO = "#7F1D1D"


def hex_para_rgb(cor: str) -> tuple[int, int, int]:
    limpa = cor.lstrip("#")
    if len(limpa) != 6:
        raise ValueError(f"Cor inválida: {cor!r}")
    return (int(limpa[0:2], 16), int(limpa[2:4], 16), int(limpa[4:6], 16))


def rgb_para_hex(valores: Iterable[float]) -> str:
    r, g, b = (max(0, min(255, round(v))) for v in valores)
    return f"#{r:02X}{g:02X}{b:02X}"


def misturar(inicio: str, fim: str, proporcao: float) -> str:
    """Mistura duas cores: 0.0 devolve `inicio` e 1.0 devolve `fim`."""
    t = max(0.0, min(1.0, proporcao))
    origem = hex_para_rgb(inicio)
    destino = hex_para_rgb(fim)
    return rgb_para_hex(a + (b - a) * t for a, b in zip(origem, destino))


def cor_alerta(nivel: float) -> str:
    """Cor do alerta para um nível de 0.0 (claro) a 1.0 (escuro)."""
    return misturar(ALERTA_CLARO, ALERTA_ESCURO, nivel)


def cor_texto_legivel(fundo: str) -> str:
    """Escolhe texto preto ou branco conforme a luminância do fundo."""
    r, g, b = hex_para_rgb(fundo)
    luminancia = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    return "#111827" if luminancia > 0.55 else "#FFFFFF"
