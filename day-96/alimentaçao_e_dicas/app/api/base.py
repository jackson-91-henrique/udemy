"""Base comum aos clientes das APIs externas.

Reúne o que o Open Food Facts e o USDA têm em comum: requisição GET com timeout,
cache em memória, conversão de falhas em ApiError e algumas funções auxiliares.
"""
from __future__ import annotations

import time

import requests

from app.utils import formatar_numero

MSG_INESPERADA = "A base de alimentos devolveu uma resposta inesperada."

# (rótulo exibido, chave, unidade, casas decimais). As chaves seguem o padrão do Open Food Facts.
NUTRIENTES_EXIBIDOS = (
    ("Valor energético", "energy-kcal_100g", "kcal", 0),
    ("Carboidratos", "carbohydrates_100g", "g", 1),
    ("Açúcares", "sugars_100g", "g", 1),
    ("Proteínas", "proteins_100g", "g", 1),
    ("Gorduras totais", "fat_100g", "g", 1),
    ("Gorduras saturadas", "saturated-fat_100g", "g", 1),
    ("Fibras", "fiber_100g", "g", 1),
    ("Sal", "salt_100g", "g", 2),
)


class ApiError(Exception):
    """Falha ao consultar uma API externa (sem conexão, tempo esgotado, limite, chave recusada ou resposta inválida)."""


class ClienteApi:
    """Base dos clientes HTTP. As subclasses definem as mensagens de erro próprias."""

    mensagem_limite = "Muitas buscas em pouco tempo. Aguarde um minuto e tente de novo."
    mensagem_acesso = "A base de alimentos recusou o acesso."

    def __init__(self, base_url, headers, timeout=10.0, cache_segundos=600, session=None):
        self.base_url = base_url.rstrip("/")
        self.headers = headers
        self.timeout = timeout
        self.cache_segundos = cache_segundos
        self.session = session if session is not None else requests.Session()
        self._cache = {}

    def _obter(self, caminho, params):
        """Faz o GET e devolve o JSON (dict). Devolve None se a base responder 404 (não encontrado)."""
        chave = (caminho, tuple(sorted(params.items())))
        agora = time.monotonic()
        if self.cache_segundos > 0:
            guardado = self._cache.get(chave)
            if guardado and agora - guardado[0] < self.cache_segundos:
                return guardado[1]

        try:
            resposta = self.session.get(
                f"{self.base_url}{caminho}",
                params=params,
                headers=self.headers,
                timeout=self.timeout,
            )
        except requests.Timeout as erro:
            raise ApiError("A base de alimentos demorou para responder. Tente novamente.") from erro
        except requests.RequestException as erro:
            raise ApiError("Não foi possível consultar a base de alimentos agora. Verifique a conexão.") from erro

        if resposta.status_code == 404:
            return None
        if resposta.status_code == 429:
            raise ApiError(self.mensagem_limite)
        if resposta.status_code in (401, 403):
            raise ApiError(self.mensagem_acesso)
        if resposta.status_code >= 400:
            raise ApiError("A base de alimentos não respondeu como esperado. Tente novamente mais tarde.")

        try:
            dados = resposta.json()
        except ValueError as erro:
            raise ApiError(MSG_INESPERADA) from erro
        if not isinstance(dados, dict):
            raise ApiError(MSG_INESPERADA)

        if self.cache_segundos > 0:
            self._cache[chave] = (agora, dados)
        return dados


def texto_limpo(valor):
    """Devolve o texto sem espaços sobrando. Valores que não são texto viram string vazia."""
    if not isinstance(valor, str):
        return ""
    return " ".join(valor.split())


def numero_ou_none(valor):
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def inteiro(valor, padrao):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return padrao


def montar_nutrientes(valores):
    """Recebe um dicionário {chave: número} (valores por 100 g) e devolve a lista usada nas páginas, no PDF e no e-mail."""
    nutrientes = []
    for rotulo, chave, unidade, casas in NUTRIENTES_EXIBIDOS:
        valor = numero_ou_none(valores.get(chave))
        nutrientes.append({
            "rotulo": rotulo,
            "chave": chave,
            "unidade": unidade,
            "casas": casas,
            "valor": valor,
            "texto": formatar_numero(valor, casas, unidade),
        })
    return nutrientes
