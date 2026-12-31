"""Configurações padrão. Podem ser sobrescritas em instance/config.py ou por variáveis de ambiente."""
from __future__ import annotations

import os
from pathlib import Path

# Pasta raiz do projeto (a que contém app/, data/, tests/ ...).
BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "troque-esta-chave-em-producao")
    DATA_DIR = BASE_DIR / "data"
    TEMPLATES_AUTO_RELOAD = True
