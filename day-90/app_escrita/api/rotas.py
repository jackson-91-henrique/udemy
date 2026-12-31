"""Rotas da API que o site usa.

As funções aqui não conhecem o servidor HTTP: recebem dados simples e devolvem
(código, dados). Assim são fáceis de testar sem abrir nenhuma porta.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from api.inspiracoes import obter_inspiracao
from api.rascunhos import salvar_rascunho
from app import __version__, config

# Limite do texto "anterior" enviado pelo site (evita pedidos enormes na URL)
TAMANHO_MAXIMO_ANTERIOR = 500

Resposta = tuple[int, dict[str, Any]]


def configuracao() -> dict[str, Any]:
    """Regras e números que o site usa. O site não guarda nenhuma cópia própria."""
    return {
        "nome": config.NOME_APP,
        "versao": __version__,
        "limiteInatividadeMs": config.LIMITE_INATIVIDADE_MS,
        "janelaAvisoMs": config.JANELA_AVISO_MS,
        "intervaloAtualizacaoMs": config.INTERVALO_ATUALIZACAO_MS,
        "duracaoPiscadaMs": config.DURACAO_PISCADA_MS,
        "quantidadePiscadas": config.QUANTIDADE_PISCADAS,
        "metaPadrao": config.META_PALAVRAS_PADRAO,
        "metaMinima": config.META_PALAVRAS_MINIMA,
        "metaMaxima": config.META_PALAVRAS_MAXIMA,
    }


def responder(
    metodo: str,
    caminho: str,
    *,
    consulta: Optional[dict[str, str]] = None,
    corpo: Any = None,
    pasta_rascunhos: Optional[Path] = None,
) -> Resposta:
    """Encaminha um pedido da API para a rota certa e devolve (código, dados)."""
    consulta = consulta or {}

    if metodo == "GET" and caminho == "/api/config":
        return 200, configuracao()
    if metodo == "GET" and caminho == "/api/inspiracao":
        return _inspiracao(consulta.get("anterior"))
    if metodo == "POST" and caminho == "/api/rascunhos":
        return _salvar(corpo, pasta_rascunhos)
    return 404, {"erro": "Rota não encontrada."}


def _inspiracao(anterior: Optional[str]) -> Resposta:
    anterior = (anterior or "")[:TAMANHO_MAXIMO_ANTERIOR] or None
    try:
        frase = obter_inspiracao(anterior=anterior)
    except (OSError, ValueError, AttributeError):
        return 500, {"erro": "Não foi possível carregar as inspirações."}
    return 200, {"frase": frase}


def _salvar(corpo: Any, pasta: Optional[Path]) -> Resposta:
    if not isinstance(corpo, dict) or not isinstance(corpo.get("texto"), str):
        return 400, {"erro": 'Envie o texto no formato {"texto": "..."}.'}

    texto = corpo["texto"]
    if len(texto.encode("utf-8")) > config.LIMITE_CORPO_BYTES:
        return 413, {"erro": "Texto grande demais para salvar."}
    if not texto.strip():
        return 422, {"erro": "Não há texto para salvar."}

    try:
        arquivo = salvar_rascunho(texto, pasta=pasta)
    except OSError:
        return 500, {"erro": "Não foi possível gravar o rascunho na pasta instance/rascunhos."}
    return 201, {"arquivo": arquivo.name}
