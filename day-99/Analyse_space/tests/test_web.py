def test_paginas_principais_respondem_200(cliente):
    caminhos = [
        "/",
        "/foguetes",
        "/foguetes?status=Aposentado",
        "/foguetes/falcon-9",
        "/lancamentos",
        "/lancamentos?q=Starlink&resultado=sucesso",
        "/lancamentos?ano_inicio=2025&ano_fim=2026&pagina=2",
        "/analise",
        "/sobre",
    ]
    for caminho in caminhos:
        assert cliente.get(caminho).status_code == 200, caminho


def test_pagina_inexistente_mostra_mensagem_amigavel(cliente):
    resposta = cliente.get("/foguetes/nao-existe")
    assert resposta.status_code == 404
    assert "Não encontramos" in resposta.get_data(as_text=True)


def test_inicio_mostra_numeros_da_base(cliente):
    html = cliente.get("/").get_data(as_text=True)
    assert "5.820" in html
    assert "91,4%" in html
    assert "Foguetes e lançamentos espaciais" in html


def test_ficha_do_falcon_9_tem_dados_e_ilustracao(cliente):
    html = cliente.get("/foguetes/falcon-9").get_data(as_text=True)
    assert "Ficha técnica" in html
    assert "714" in html
    assert "/static/fotos/foguetes/falcon-9.svg" in html
    assert "22,8 t" in html


def test_paginacao_da_lista_de_lancamentos(cliente):
    html = cliente.get("/lancamentos?pagina=2").get_data(as_text=True)
    assert "Página anterior" in html
    assert "pagina=3" in html


def test_filtros_do_catalogo_de_foguetes(cliente):
    html = cliente.get("/foguetes?status=Ativo").get_data(as_text=True)
    assert 'aria-current="page"' in html
    assert "Falcon 9" in html
    assert "Space Shuttle" not in html


def test_analise_mostra_graficos_e_leitura_dos_dados(cliente):
    html = cliente.get("/analise").get_data(as_text=True)
    assert 'id="dados-analise"' in html
    assert 'id="grafico-anos"' in html
    assert "Quem lidera, por período" in html
    assert "Cuidado com a comparação dos anos 2020" in html
    assert "Dez" in html


def test_pagina_de_fontes_cita_as_licencas(cliente):
    html = cliente.get("/sobre").get_data(as_text=True)
    assert "CC-BY-4.0" in html
    assert "MIT" in html


def test_ilustracoes_e_capa_sao_servidas(cliente):
    for caminho in ["/static/fotos/foguetes/electron.svg", "/static/img/hero-lancamento.svg",
                    "/static/img/logo.svg", "/static/favicon.ico", "/static/css/style.css",
                    "/static/js/analise.js", "/static/js/main.js"]:
        resposta = cliente.get(caminho)
        assert resposta.status_code == 200, caminho
