"""Testes das páginas de alimentos in natura: busca separada, /frutas, detalhe, PDF e e-mail."""
from app.api import ApiError
from tests.dados_usda import BANANA_USDA_DETALHE

FDC = BANANA_USDA_DETALHE["fdcId"]


def texto(resposta):
    return resposta.get_data(as_text=True)


def test_busca_de_banana_mostra_in_natura_antes_dos_industrializados(client, usda):
    resposta = client.get("/buscar?q=banana")
    corpo = texto(resposta)

    assert resposta.status_code == 200
    assert usda.buscas == [("banana raw", 1, 8)]
    assert corpo.index("Alimentos in natura") < corpo.index("Produtos industrializados")
    assert "Bananas, raw" in corpo
    assert f"/natural/{FDC}" in corpo


def test_termo_fora_da_lista_faz_busca_livre_na_usda(client, usda):
    corpo = texto(client.get("/buscar?q=jackfruit"))

    assert usda.buscas == [("jackfruit", 1, 8)]
    assert "busca livre" in corpo


def test_paginas_seguintes_nao_repetem_a_secao_in_natura(client, usda, cliente):
    cliente.total = 30
    cliente.paginas = 3
    client.get("/buscar?q=banana&pagina=2")
    assert usda.buscas == []


def test_erro_da_usda_nao_esconde_os_industrializados(client, usda):
    usda.erro = ApiError("USDA fora do ar de teste")
    resposta = client.get("/buscar?q=banana")
    corpo = texto(resposta)

    assert resposta.status_code == 200
    assert "USDA fora do ar de teste" in corpo
    assert "Aveia em flocos" in corpo


def test_pagina_de_frutas_lista_os_alimentos(client):
    resposta = client.get("/frutas")
    corpo = texto(resposta)

    assert resposta.status_code == 200
    assert "Limão-siciliano" in corpo
    assert "Proteínas e laticínios" in corpo


def test_detalhe_de_alimento_in_natura_sem_codigo_de_barras(client):
    resposta = client.get(f"/natural/{FDC}")
    corpo = texto(resposta)

    assert resposta.status_code == 200
    assert "Bananas, raw" in corpo
    assert "89 kcal" in corpo
    assert "USDA FoodData Central" in corpo
    assert "Número FDC" in corpo
    assert "Código de barras" not in corpo


def test_alimento_in_natura_inexistente_da_404(client):
    assert client.get("/natural/12").status_code == 404


def test_pdf_de_alimento_in_natura(client):
    resposta = client.get(f"/natural/{FDC}/pdf")

    assert resposta.status_code == 200
    assert resposta.get_data().startswith(b"%PDF")
    assert "bananas-raw.pdf" in resposta.headers["Content-Disposition"]


def test_email_de_alimento_in_natura_com_endereco_invalido(client):
    resposta = client.post(f"/natural/{FDC}/email", data={"email": "errado"}, follow_redirects=True)
    assert "Informe um e-mail válido" in texto(resposta)


def test_inicio_mostra_atalho_para_frutas(client):
    assert "/frutas" in texto(client.get("/"))
