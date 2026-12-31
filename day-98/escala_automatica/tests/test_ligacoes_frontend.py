"""Confere que o JavaScript e as páginas/rotas se encaixam: ids, seletores,
nomes de funções exportadas e URLs da API. Pega erros de 'nome diferente'."""
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
JS = RAIZ / "static" / "js"

PAGINAS = [
    ("/escala?ano=2027&mes=9", "escala.js"),
    ("/escala/medicos", "medicos.js"),
    ("/escala/trocas", "trocas.js"),
]


@pytest.fixture
def com_dados(client, medicos):
    client.post("/api/escala/gerar", json={"ano": 2027, "mes": 9})
    return client


@pytest.mark.parametrize("caminho, arquivo", PAGINAS)
def test_ids_e_seletores_usados_pelo_js_existem_na_pagina(com_dados, caminho, arquivo):
    js = (JS / arquivo).read_text(encoding="utf-8")
    html = com_dados.get(caminho).get_data(as_text=True)

    ids = set(re.findall(r'getElementById\("([^"]+)"\)', js))
    faltando_ids = sorted(i for i in ids if f'id="{i}"' not in html)
    assert not faltando_ids, f"{arquivo} procura ids que {caminho} não tem: {faltando_ids}"

    seletores = set(re.findall(r"\[(data-[a-z-]+)\]", js))
    faltando_seletores = sorted(s for s in seletores if f"{s}=" not in html)
    assert not faltando_seletores, f"{arquivo} procura atributos que {caminho} não tem: {faltando_seletores}"


def test_funcoes_usadas_de_window_escala_sao_exportadas_por_app_js():
    app_js = (JS / "app.js").read_text(encoding="utf-8")
    bloco = re.search(r"window\.Escala\s*=\s*\{([^}]*)\}", app_js).group(1)
    exportados = {n.strip() for n in bloco.split(",") if n.strip()}

    usados = set()
    for arquivo in ["escala.js", "medicos.js", "trocas.js"]:
        js = (JS / arquivo).read_text(encoding="utf-8")
        for grupo in re.findall(r"const \{([^}]+)\} = window\.Escala;", js):
            usados.update(n.strip() for n in grupo.split(",") if n.strip())
        usados.update(re.findall(r"window\.Escala\.(\w+)", js))

    faltando = sorted(usados - exportados)
    assert not faltando, f"funções usadas mas não exportadas por app.js: {faltando}"


def test_urls_chamadas_pelo_js_existem_na_api(app):
    adaptador = app.url_map.bind("localhost")
    padrao = re.compile(r'api\(\s*[`"](/api/[^`"]+)[`"]')
    chamadas = []
    for arquivo in ["escala.js", "medicos.js", "trocas.js"]:
        js = (JS / arquivo).read_text(encoding="utf-8")
        for m in padrao.finditer(js):
            caminho = re.sub(r"\$\{[^}]*\}", "1", m.group(1))
            depois = js[m.end():]
            opcao = re.match(r'\s*,\s*\{\s*method:\s*"(\w+)"', depois)
            metodo = opcao.group(1) if opcao else "GET"
            chamadas.append((arquivo, metodo, caminho))

    assert chamadas, "nenhuma chamada à API encontrada nos scripts"
    for arquivo, metodo, caminho in chamadas:
        try:
            adaptador.match(caminho, method=metodo)
        except Exception as erro:
            raise AssertionError(f"{arquivo} chama {metodo} {caminho}, que não existe na API") from erro
