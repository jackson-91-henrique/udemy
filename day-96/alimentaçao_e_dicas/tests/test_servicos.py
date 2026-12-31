"""Testes do PDF e do envio de e-mail (sem enviar nada de verdade)."""
import smtplib

import pytest

from app.api import normalizar_produto
from app.services import email_service
from app.services.email_service import EmailError, EmailNaoConfigurado, enviar_email, montar_corpo_email
from app.services.pdf_service import gerar_pdf_alimento
from app.utils import email_valido, slugify
from tests.dados import PRODUTO_BRUTO

CONFIG_EMAIL = {
    "MAIL_SERVER": "smtp.exemplo.com",
    "MAIL_PORT": 587,
    "MAIL_USE_TLS": True,
    "MAIL_USERNAME": "usuario",
    "MAIL_PASSWORD": "senha",
    "MAIL_DEFAULT_SENDER": "nao-responda@exemplo.com",
}


@pytest.fixture
def smtp_falso(monkeypatch):
    """Troca smtplib.SMTP por uma versão falsa que só registra o que foi pedido."""
    registro = {"host": None, "porta": None, "tls": False, "login": None, "mensagem": None}

    class SMTPFalso:
        def __init__(self, host, port, timeout=None):
            registro["host"] = host
            registro["porta"] = port

        def __enter__(self):
            return self

        def __exit__(self, tipo, valor, tb):
            return False

        def starttls(self, context=None):
            registro["tls"] = context is not None

        def login(self, usuario, senha):
            registro["login"] = (usuario, senha)

        def send_message(self, mensagem):
            registro["mensagem"] = mensagem

    monkeypatch.setattr(email_service.smtplib, "SMTP", SMTPFalso)
    return registro


def test_gera_pdf_valido():
    produto = normalizar_produto(PRODUTO_BRUTO)
    pdf = gerar_pdf_alimento(produto)

    assert pdf.startswith(b"%PDF")
    assert pdf.rstrip().endswith(b"%%EOF")


def test_pdf_aceita_caracteres_especiais_sem_quebrar():
    produto = normalizar_produto({
        "code": "1",
        "product_name": "Pão <b>&</b> 😀 — ção",
        "ingredients_text": "Farinha & sal < 1% > 0",
        "nutriments": {},
    })
    pdf = gerar_pdf_alimento(produto)

    assert pdf.startswith(b"%PDF")


def test_slugify_gera_nome_de_arquivo_simples():
    assert slugify("Pão integral 2 kg!") == "pao-integral-2-kg"
    assert slugify("") == "alimento"


def test_email_valido():
    assert email_valido("pessoa@exemplo.com")
    assert not email_valido("pessoa@")
    assert not email_valido("pessoa exemplo@x.com")
    assert not email_valido("")


def test_montar_corpo_escapa_html_e_lista_nutrientes():
    produto = normalizar_produto({**PRODUTO_BRUTO, "product_name": "<script>alerta</script>"})
    texto, html = montar_corpo_email(produto)

    assert "Valores por 100 g" in texto
    assert "- Carboidratos: 66,3 g" in texto
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_enviar_email_sem_configuracao_levanta_erro_claro():
    with pytest.raises(EmailNaoConfigurado, match="não foi configurado"):
        enviar_email("pessoa@exemplo.com", "Assunto", "texto", "<p>html</p>", {"MAIL_SERVER": None})


def test_enviar_email_usa_tls_login_e_anexo(smtp_falso):
    enviar_email(
        "pessoa@exemplo.com",
        "Assunto de teste",
        "texto",
        "<p>html</p>",
        CONFIG_EMAIL,
        anexos=[("aveia.pdf", b"%PDF-teste")],
    )

    assert smtp_falso["host"] == "smtp.exemplo.com"
    assert smtp_falso["porta"] == 587
    assert smtp_falso["tls"] is True
    assert smtp_falso["login"] == ("usuario", "senha")

    mensagem = smtp_falso["mensagem"]
    assert mensagem["To"] == "pessoa@exemplo.com"
    assert mensagem["Subject"] == "Assunto de teste"
    anexos = list(mensagem.iter_attachments())
    assert len(anexos) == 1
    assert anexos[0].get_filename() == "aveia.pdf"


def test_falha_do_servidor_vira_emailerror(monkeypatch):
    class SMTPQueFalha:
        def __init__(self, host, port, timeout=None):
            pass

        def __enter__(self):
            return self

        def __exit__(self, tipo, valor, tb):
            return False

        def starttls(self, context=None):
            pass

        def login(self, usuario, senha):
            raise smtplib.SMTPAuthenticationError(535, b"senha invalida")

        def send_message(self, mensagem):
            pass

    monkeypatch.setattr(email_service.smtplib, "SMTP", SMTPQueFalha)
    with pytest.raises(EmailError, match="recusou o usuário ou a senha"):
        enviar_email("pessoa@exemplo.com", "Assunto", "texto", "<p>html</p>", CONFIG_EMAIL)


def test_servidor_inacessivel_vira_mensagem_de_conexao(monkeypatch):
    class SMTPSemConexao:
        def __init__(self, host, port, timeout=None):
            raise OSError("servidor não encontrado")

    monkeypatch.setattr(email_service.smtplib, "SMTP", SMTPSemConexao)
    with pytest.raises(EmailError, match="Não foi possível conectar ao servidor de e-mail"):
        enviar_email("pessoa@exemplo.com", "Assunto", "texto", "<p>html</p>", CONFIG_EMAIL)


def test_email_nao_configurado_indica_as_variaveis():
    with pytest.raises(EmailNaoConfigurado, match="MAIL_SERVER"):
        enviar_email("pessoa@exemplo.com", "Assunto", "texto", "<p>html</p>", {"MAIL_SERVER": None})


def test_corpo_de_alimento_in_natura_nao_mostra_codigo_de_barras():
    from app.api import normalizar_alimento_usda
    from tests.dados_usda import BANANA_USDA_DETALHE

    produto = normalizar_alimento_usda(BANANA_USDA_DETALHE)
    texto, html = montar_corpo_email(produto)

    assert "Número FDC:" in texto
    assert "Código de barras" not in texto
    assert "USDA FoodData Central" in texto
    assert "Open Food Facts" not in texto
