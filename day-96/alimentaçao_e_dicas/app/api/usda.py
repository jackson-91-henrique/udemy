"""Cliente da base USDA FoodData Central (alimentos in natura: frutas, legumes, grãos...).

Documentação oficial: https://fdc.nal.usda.gov/api-spec/fdc_api.html
- Os nomes e as categorias vêm em inglês.
- Os valores nutricionais são por 100 g.
- Sem chave própria, a API usa "DEMO_KEY", que tem limite baixo. Para uso normal,
  cadastre uma chave gratuita em https://fdc.nal.usda.gov/api-key-signup e coloque-a em USDA_API_KEY.
"""
from __future__ import annotations

import math

from app.api.base import ClienteApi, inteiro, montar_nutrientes, numero_ou_none, texto_limpo
from app.utils import formatar_numero

# Nome usado para guardar o cliente em app.extensions
EXTENSAO_USDA = "usda"

# Só os conjuntos de alimentos básicos (sem produtos de marca).
# Isso evita que "banana" traga bolinhos, sucos e outros produtos prontos.
TIPOS_IN_NATURA = "Foundation,SR Legacy"

# Número do nutriente na base USDA -> chave usada no Open Food Facts (ver app/api/base.py)
NUTRIENTE_PARA_CHAVE = {
    "208": "energy-kcal_100g",
    "203": "proteins_100g",
    "204": "fat_100g",
    "205": "carbohydrates_100g",
    "269": "sugars_100g",
    "291": "fiber_100g",
    "606": "saturated-fat_100g",
}
SODIO = "307"  # em miligramas
# Sal (g) = sódio (mg) x 2,5 / 1000
FATOR_SAL_POR_SODIO = 2.5 / 1000

MSG_SEM_INGREDIENTES = "Alimento in natura: não tem lista de ingredientes."


class UsdaClient(ClienteApi):
    """Consulta a base USDA FoodData Central."""

    mensagem_limite = (
        "Limite de consultas da base USDA atingido. Aguarde um pouco ou cadastre sua chave "
        "gratuita em USDA_API_KEY no arquivo .env."
    )
    mensagem_acesso = "A chave da base USDA foi recusada. Confira USDA_API_KEY no arquivo .env."

    def __init__(self, base_url, api_key, timeout=10.0, cache_segundos=600, session=None):
        super().__init__(
            base_url,
            headers={"User-Agent": "AlimentacaoEDicas/1.0 (projeto de estudo)", "Accept": "application/json"},
            timeout=timeout,
            cache_segundos=cache_segundos,
            session=session,
        )
        self.api_key = (api_key or "").strip() or "DEMO_KEY"

    def buscar(self, consulta, pagina=1, tamanho=8):
        """Busca alimentos in natura pelo nome em inglês (ex.: 'banana raw')."""
        consulta = texto_limpo(consulta)
        if not consulta:
            return {"total": 0, "pagina": 1, "paginas": 0, "produtos": []}

        dados = self._obter(
            "/foods/search",
            {
                "api_key": self.api_key,
                "query": consulta,
                "dataType": TIPOS_IN_NATURA,
                "pageSize": tamanho,
                "pageNumber": pagina,
            },
        ) or {}
        total = inteiro(dados.get("totalHits"), 0)
        produtos = [
            normalizar_alimento_usda(item)
            for item in (dados.get("foods") or [])
            if isinstance(item, dict) and item.get("fdcId")
        ]
        return {
            "total": total,
            "pagina": inteiro(dados.get("currentPage"), pagina),
            "paginas": math.ceil(total / tamanho) if total else 0,
            "produtos": produtos,
        }

    def obter_alimento(self, fdc_id):
        """Busca um alimento pelo número FDC. Retorna None se ele não existir."""
        fdc_id = str(fdc_id or "")
        if not fdc_id.isdigit():
            return None
        dados = self._obter(f"/food/{fdc_id}", {"api_key": self.api_key})
        if dados is None or not dados.get("fdcId"):
            return None
        return normalizar_alimento_usda(dados)


def normalizar_alimento_usda(bruto):
    """Converte o alimento da USDA no mesmo formato dos produtos do Open Food Facts.

    Aceita os dois formatos que a API devolve: a busca (value/nutrientNumber)
    e o detalhe (amount + nutrient.number).
    """
    valores = {}
    for item in bruto.get("foodNutrients") or []:
        if not isinstance(item, dict):
            continue
        numero, valor = _numero_e_valor(item)
        if numero in NUTRIENTE_PARA_CHAVE:
            valores[NUTRIENTE_PARA_CHAVE[numero]] = valor
        elif numero == SODIO and valor is not None:
            valores["salt_100g"] = valor * FATOR_SAL_POR_SODIO

    # Na busca, a categoria vem como texto; no detalhe, como objeto com "description"
    categoria = bruto.get("foodCategory")
    if isinstance(categoria, dict):
        categoria = categoria.get("description")
    energia = valores.get("energy-kcal_100g")
    return {
        "fonte": "usda",
        "codigo": str(bruto.get("fdcId")),
        "nome": texto_limpo(bruto.get("description")) or "Alimento sem nome",
        "marcas": "",
        "quantidade": "",
        "categorias": texto_limpo(categoria),
        "nutriscore": "",
        "ingredientes": MSG_SEM_INGREDIENTES,
        "imagem": "",
        "imagem_miniatura": "",
        "energia_100g": formatar_numero(energia, 0, "kcal"),
        "nutrientes": montar_nutrientes(valores),
    }


def _numero_e_valor(item):
    """Lê o número do nutriente e a quantidade, nos dois formatos da API."""
    nutriente = item.get("nutrient") if isinstance(item.get("nutrient"), dict) else {}
    numero = item.get("nutrientNumber") or item.get("number") or nutriente.get("number")
    bruto = item.get("amount") if "amount" in item else item.get("value")
    return str(numero or "").strip(), numero_ou_none(bruto)
