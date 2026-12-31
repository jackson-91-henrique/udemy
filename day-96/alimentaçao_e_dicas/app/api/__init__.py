"""Integrações com APIs externas."""
from app.api.base import ApiError, ClienteApi
from app.api.openfoodfacts import EXTENSAO_CLIENTE, OpenFoodFactsClient, normalizar_produto
from app.api.usda import EXTENSAO_USDA, UsdaClient, normalizar_alimento_usda

__all__ = [
    "ApiError",
    "ClienteApi",
    "EXTENSAO_CLIENTE",
    "EXTENSAO_USDA",
    "OpenFoodFactsClient",
    "UsdaClient",
    "normalizar_alimento_usda",
    "normalizar_produto",
]
