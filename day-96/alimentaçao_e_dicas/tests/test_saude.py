"""Testes da parte para diabetes: porção, carboidratos, classificação, páginas, PDF e e-mail."""
import pytest

from app.api import normalizar_produto
from app.services import email_service
from app.services.saude import (
    AVISO_SAUDE,
    classificar_acucar,
    classificar_fibra,
    classificar_gordura_saturada,
    classificar_sal,
    limitar_porcao,
    resumo_carboidratos,
    tabela_para_diabetes,
    texto_porcao,
)
from tests.dados import PRODUTO_BRUTO

CODIGO = PRODUTO_BRUTO["code"]


def texto(resposta):
    return resposta.get_data(as_text=True)


def linha_da_tabela(produto, porcao, chave):
    return next(linha for linha in tabela_para_diabetes(produto, porcao) if linha["chave"] == chave)


# ---------- Classificação (limites da rotulagem brasileira, por 100 g) ----------

def test_acucar_baixo_medio_e_alto():
    assert classificar_acucar(5)[1] == "Baixo"
    assert classificar_acucar(10)[1] == "Médio"
    assert classificar_acucar(15)[1] == "Alto"


def test_sal_usa_120_e_600_mg_de_sodio():
    assert classificar_sal(0.3)[1] == "Baixo"
    assert classificar_sal(1.0)[1] == "Médio"
    assert classificar_sal(1.5)[1] == "Alto"


def test_gordura_saturada_baixa_e_alta():
    assert classificar_gordura_saturada(1.5)[1] == "Baixo"
    assert classificar_gordura_saturada(6)[1] == "Alto"


def test_fibras_fonte_e_rico():
    assert classificar_fibra(3) == ("bom", "Fonte de fibras")
    assert classificar_fibra(6) == ("bom", "Rico em fibras")
    assert classificar_fibra(1) == ("neutro", "Pouca fibra")


def test_sem_valor_nao_ha_classificacao():
    assert classificar_acucar(None) == (None, None)


# ---------- Porção ----------

def test_limitar_porcao_aceita_virgula_e_corrige_limites():
    assert limitar_porcao("12,5") == 12.5
    assert limitar_porcao("0") == 1.0
    assert limitar_porcao("5000") == 1000.0
    assert limitar_porcao("abc") == 100.0
    assert limitar_porcao(None) == 100.0
    assert limitar_porcao("nan") == 100.0


def test_texto_porcao_sem_casas_quando_inteira():
    assert texto_porcao(100.0) == "100 g"
    assert texto_porcao(12.5) == "12,5 g"


# ---------- Tabela e carboidratos ----------

def test_tabela_calcula_os_valores_na_porcao():
    produto = normalizar_produto(PRODUTO_BRUTO)
    linha = linha_da_tabela(produto, 200, "carbohydrates_100g")

    assert linha["por_100"] == "66,3 g"
    assert linha["na_porcao"] == "132,6 g"
    assert linha["destaque"] is True


def test_classificacao_do_produto_de_aveia():
    produto = normalizar_produto(PRODUTO_BRUTO)

    assert linha_da_tabela(produto, 100, "sugars_100g")["classificacao"] == "Baixo"
    assert linha_da_tabela(produto, 100, "salt_100g")["classificacao"] == "Baixo"
    assert linha_da_tabela(produto, 100, "fiber_100g")["classificacao"] == "Rico em fibras"
    assert linha_da_tabela(produto, 100, "energy-kcal_100g")["classificacao"] == ""


def test_resumo_de_carboidratos_converte_em_porcoes():
    produto = normalizar_produto(PRODUTO_BRUTO)
    resumo = resumo_carboidratos(produto, 200)

    assert resumo["na_porcao"] == "132,6 g"
    assert resumo["porcoes"] == "13,3"
    assert resumo["por_porcao"] == 10


def test_produto_sem_carboidratos_nao_tem_resumo():
    produto = normalizar_produto({"code": "1234", "product_name": "Sem dados"})
    assert resumo_carboidratos(produto, 100) is None


# ---------- Páginas ----------

def test_pagina_mostra_a_porcao_pedida(client):
    corpo = texto(client.get(f"/alimento/{CODIGO}?porcao=200"))

    assert "Na porção (200 g)" in corpo
    assert "132,6 g" in corpo
    assert "13,3" in corpo
    assert "Rico em fibras" in corpo


def test_porcao_invalida_volta_para_100_gramas(client):
    corpo = texto(client.get(f"/alimento/{CODIGO}?porcao=muito"))
    assert "Na porção (100 g)" in corpo


def test_pagina_traz_o_aviso_de_saude(client):
    corpo = texto(client.get(f"/alimento/{CODIGO}"))
    assert "não substituem a orientação de médico" in corpo
    assert "índice glicêmico" in corpo


def test_pdf_com_porcao(client):
    resposta = client.get(f"/alimento/{CODIGO}/pdf?porcao=200")

    assert resposta.status_code == 200
    assert resposta.get_data().startswith(b"%PDF")


def test_formulario_de_email_leva_a_porcao(client):
    corpo = texto(client.get(f"/alimento/{CODIGO}?porcao=250"))
    assert 'name="porcao" value="250"' in corpo


# ---------- E-mail ----------

def test_corpo_do_email_inclui_a_porcao_e_o_aviso():
    produto = normalizar_produto(PRODUTO_BRUTO)
    texto_email, html = email_service.montar_corpo_email(produto, 200)

    assert "Para quem tem diabetes (porção de 200 g)" in texto_email
    assert "132,6 g" in texto_email
    assert AVISO_SAUDE in texto_email
    assert "132,6 g" in html


@pytest.fixture
def smtp_registro(monkeypatch):
    registro = {"mensagem": None}

    class SMTPFalso:
        def __init__(self, host, port, timeout=None):
            pass

        def __enter__(self):
            return self

        def __exit__(self, tipo, valor, tb):
            return False

        def starttls(self, context=None):
            pass

        def login(self, usuario, senha):
            pass

        def send_message(self, mensagem):
            registro["mensagem"] = mensagem

    monkeypatch.setattr(email_service.smtplib, "SMTP", SMTPFalso)
    return registro


def test_email_enviado_com_a_porcao_do_formulario(client_com_email, smtp_registro):
    client_com_email.post(
        f"/alimento/{CODIGO}/email",
        data={"email": "pessoa@exemplo.com", "porcao": "200"},
        follow_redirects=True,
    )

    mensagem = smtp_registro["mensagem"]
    assert mensagem is not None
    corpo = mensagem.get_body(preferencelist=("plain",)).get_content()
    assert "132,6 g" in corpo
