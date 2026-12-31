"""Blueprint da API JSON (registrado com prefixo /api)."""
from .routes import bp as api_bp

__all__ = ["api_bp"]
