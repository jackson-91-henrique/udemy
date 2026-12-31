"""Confere se as pastas e arquivos esperados estão no lugar certo."""

import pytest

from app import config

RAIZ = config.BASE_DIR

ARQUIVOS_OBRIGATORIOS = [
    "run.py",
    "requirements.txt",
    "package.json",
    "pytest.ini",
    "README.md",
    ".gitignore",
    "app/__init__.py",
    "app/config.py",
    "app/servidor.py",
    "api/__init__.py",
    "api/inspiracoes.py",
    "api/rascunhos.py",
    "api/rotas.py",
    "static/css/estilo.css",
    "static/js/motor.js",
    "static/js/site.js",
    "static/img/logo.png",
    "static/favicon/favicon.ico",
    "static/fotos/.gitkeep",
    "templates/inspiracoes.json",
    "web/index.html",
    "docs/guia_de_uso.md",
    "docs/arquitetura.md",
    "instance/.gitkeep",
    "tests/__init__.py",
    "tests/js/motor.test.mjs",
]

PASTAS_OBRIGATORIAS = [
    "app",
    "api",
    "static",
    "static/css",
    "static/fotos",
    "static/img",
    "static/js",
    "static/favicon",
    "templates",
    "web",
    "docs",
    "instance",
    "tests",
    "tests/js",
]

# Arquivos da versão com janela Tkinter: a janela foi substituída pelo site
ARQUIVOS_REMOVIDOS = [
    "app/janela.py",
    "app/main.py",
    "app/motor.py",
    "app/teclas.py",
    "app/cores.py",
    "tests/test_janela.py",
    "tests/test_motor.py",
    "tests/test_teclas_e_cores.py",
]


@pytest.mark.parametrize("caminho", ARQUIVOS_OBRIGATORIOS)
def test_arquivo_existe(caminho):
    assert (RAIZ / caminho).is_file(), f"Faltando o arquivo: {caminho}"


@pytest.mark.parametrize("pasta", PASTAS_OBRIGATORIAS)
def test_pasta_existe(pasta):
    assert (RAIZ / pasta).is_dir(), f"Faltando a pasta: {pasta}"


@pytest.mark.parametrize("caminho", ARQUIVOS_REMOVIDOS)
def test_arquivo_da_janela_tk_foi_removido(caminho):
    assert not (RAIZ / caminho).exists(), f"Apague: {caminho}"


def test_nenhum_codigo_do_app_usa_tkinter():
    fontes = [RAIZ / "run.py", *(RAIZ / "app").glob("*.py"), *(RAIZ / "api").glob("*.py")]
    for arquivo in fontes:
        texto = arquivo.read_text(encoding="utf-8")
        assert "import tkinter" not in texto and "from tkinter" not in texto, (
            f"Remova o Tkinter de {arquivo.relative_to(RAIZ)}"
        )
