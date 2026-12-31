import re
from pathlib import Path

from app.api.routes import GRAFICOS


def test_pagina_inicial(client):
    resposta = client.get("/")
    assert resposta.status_code == 200
    html = resposta.get_data(as_text=True)
    assert "Analyse" in html and "Police" in html
    assert "2.535" in html  # número no padrão brasileiro


def test_pagina_analise_urls_dos_graficos_respondem(client):
    html = client.get("/analise").get_data(as_text=True)
    urls = set(re.findall(r'data-url="([^"]+)"', html))
    assert len(urls) == 16
    for url in urls:
        assert client.get(url).status_code == 200, url


def test_recursos_estaticos_existem(client):
    recursos = [
        "/static/css/style.css",
        "/static/js/graficos.js",
        "/static/js/vendor/plotly.min.js",
        "/static/favicon/favicon.svg",
        "/static/img/logo.svg",
    ]
    for caminho in recursos:
        assert client.get(caminho).status_code == 200, caminho


def test_logo_e_favicon_aparecem_nas_paginas(client):
    html = client.get("/").get_data(as_text=True)
    assert 'href="/static/favicon/favicon.svg"' in html
    assert 'src="/static/img/logo.svg"' in html


def test_nomes_dos_graficos_batem_entre_api_html_e_js(client):
    html = client.get("/analise").get_data(as_text=True)
    nomes_html = set(re.findall(r'data-grafico="([^"]+)"', html))
    js = Path(client.application.static_folder, "js", "graficos.js").read_text(encoding="utf-8")
    nomes_js = set(re.findall(r"^    '([a-z-]+)': function", js, flags=re.M))
    assert nomes_html <= set(GRAFICOS)
    assert nomes_js == set(GRAFICOS)


def test_pagina_inexistente_mostra_404_em_html(client):
    resposta = client.get("/pagina-que-nao-existe")
    assert resposta.status_code == 404
    assert "Página não encontrada" in resposta.get_data(as_text=True)


def test_loja_e_carrinho_foram_removidos(client):
    for caminho in ["/loja", "/loja/pantanal", "/carrinho", "/carrinho/adicionar"]:
        assert client.get(caminho).status_code == 404, caminho
    assert client.post("/carrinho/adicionar", data={"foto_id": "x"}).status_code == 404
    assert client.get("/static/img/hero-natureza.jpg").status_code == 404
    assert client.get("/static/fotos/lencois-1.jpg").status_code == 404


def test_paginas_nao_mencionam_loja_nem_carrinho(client):
    for caminho in ["/", "/analise"]:
        html = client.get(caminho).get_data(as_text=True).lower()
        assert "loja" not in html, caminho
        assert "carrinho" not in html, caminho
        assert "pagamento" not in html, caminho
