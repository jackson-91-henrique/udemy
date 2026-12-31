"""Cliente da API pública do Open Food Facts (produtos industrializados).

A API é gratuita e não precisa de chave. Documentação oficial:
https://openfoodfacts.github.io/openfoodfacts-server/api/

Pontos importantes:
- Busca por texto usa /cgi/search.pl (é a única forma de busca livre na API).
- A busca é filtrada pelo país (OFF_PAIS, padrão "brazil") e ordenada pela popularidade.
  Se não houver nenhum produto do país, a busca é refeita no mundo todo e a página avisa.
- Produto pelo código de barras usa /api/v2/product/<codigo>.json com o parâmetro fields.
- A API pede um User-Agent que identifique a aplicação.
- As buscas têm limite de uso (cerca de 10 por minuto), por isso há um cache simples.
"""
from __future__ import annotations

import math

from app.api.base import (
    NUTRIENTES_EXIBIDOS,
    ClienteApi,
    inteiro,
    montar_nutrientes,
    numero_ou_none,
    texto_limpo,
)
from app.utils import CODIGO_RE, formatar_numero

# Nome usado para guardar o cliente em app.extensions (evita erro de digitação)
EXTENSAO_CLIENTE = "openfoodfacts"

# Campos pedidos ao consultar um produto pelo código de barras
CAMPOS_PRODUTO = (
    "code,product_name,product_name_pt,generic_name,brands,categories,quantity,"
    "nutriscore_grade,image_front_url,image_front_small_url,"
    "ingredients_text,ingredients_text_pt,nutriments"
)

NUTRISCORE_VALIDOS = ("a", "b", "c", "d", "e")


class OpenFoodFactsClient(ClienteApi):
    """Faz as chamadas HTTP ao Open Food Facts e devolve dicionários simples."""

    mensagem_limite = "Muitas buscas em pouco tempo. Aguarde um minuto e tente de novo."

    def __init__(self, base_url, user_agent, timeout=10.0, cache_segundos=600, session=None, pais="brazil"):
        super().__init__(
            base_url,
            headers={"User-Agent": user_agent, "Accept": "application/json"},
            timeout=timeout,
            cache_segundos=cache_segundos,
            session=session,
        )
        self.pais = (pais or "").strip().lower() or None

    def buscar(self, termo, pagina=1, tamanho=12):
        """Busca produtos pelo nome. Retorna total, página, número de páginas, produtos e se vieram de outro país."""
        termo = texto_limpo(termo)
        if not termo:
            return {"total": 0, "pagina": 1, "paginas": 0, "produtos": [], "fora_do_pais": False}

        resultado = self._buscar_pagina(termo, pagina, tamanho, self.pais)
        fora_do_pais = False
        if resultado["total"] == 0 and self.pais:
            resultado = self._buscar_pagina(termo, pagina, tamanho, None)
            fora_do_pais = resultado["total"] > 0
        resultado["fora_do_pais"] = fora_do_pais
        return resultado

    def _buscar_pagina(self, termo, pagina, tamanho, pais):
        parametros = {
            "search_terms": termo,
            "search_simple": 1,
            "action": "process",
            "json": 1,
            "page": pagina,
            "page_size": tamanho,
            "sort_by": "unique_scans_n",  # produtos mais escaneados primeiro
        }
        if pais:
            parametros.update({
                "tagtype_0": "countries",
                "tag_contains_0": "contains",
                "tag_0": pais,
            })

        dados = self._obter("/cgi/search.pl", parametros) or {}
        total = inteiro(dados.get("count"), 0)
        produtos = [
            normalizar_produto(item)
            for item in (dados.get("products") or [])
            if isinstance(item, dict) and item.get("code")
        ]
        return {
            "total": total,
            "pagina": inteiro(dados.get("page"), pagina),
            "paginas": math.ceil(total / tamanho) if total else 0,
            "produtos": produtos,
        }

    def obter_produto(self, codigo):
        """Busca um produto pelo código de barras. Retorna None se ele não existir na base."""
        codigo = str(codigo or "")
        if not CODIGO_RE.fullmatch(codigo):
            return None

        dados = self._obter(f"/api/v2/product/{codigo}.json", {"fields": CAMPOS_PRODUTO})
        if dados is None:
            return None
        produto = dados.get("product")
        if dados.get("status") != 1 or not isinstance(produto, dict):
            return None
        return normalizar_produto(produto, codigo_padrao=codigo)


def normalizar_produto(bruto, codigo_padrao=""):
    """Converte o produto do Open Food Facts em um dicionário simples.

    Esse dicionário é usado pelas páginas, pelo PDF e pelo e-mail.
    """
    nutrientes_brutos = bruto.get("nutriments") or {}
    nutriscore = _primeiro_texto(bruto, "nutriscore_grade", "nutrition_grades").lower()

    valores = {
        chave: numero_ou_none(nutrientes_brutos.get(chave))
        for _rotulo, chave, _unidade, _casas in NUTRIENTES_EXIBIDOS
    }
    energia = valores.get("energy-kcal_100g")

    return {
        "fonte": "off",
        "codigo": str(bruto.get("code") or codigo_padrao),
        "nome": _primeiro_texto(bruto, "product_name_pt", "product_name", "generic_name") or "Produto sem nome",
        "marcas": _primeiro_texto(bruto, "brands"),
        "quantidade": _primeiro_texto(bruto, "quantity"),
        "categorias": _primeiro_texto(bruto, "categories"),
        "nutriscore": nutriscore if nutriscore in NUTRISCORE_VALIDOS else "",
        "ingredientes": _primeiro_texto(bruto, "ingredients_text_pt", "ingredients_text"),
        "imagem": _primeiro_texto(bruto, "image_front_url", "image_front_small_url"),
        "imagem_miniatura": _primeiro_texto(bruto, "image_front_small_url", "image_front_url"),
        "energia_100g": formatar_numero(energia, 0, "kcal"),
        "nutrientes": montar_nutrientes(valores),
    }


def _primeiro_texto(dados, *chaves):
    """Retorna o primeiro campo de texto preenchido, com espaços normalizados."""
    for chave in chaves:
        texto = texto_limpo(dados.get(chave))
        if texto:
            return texto
    return ""
