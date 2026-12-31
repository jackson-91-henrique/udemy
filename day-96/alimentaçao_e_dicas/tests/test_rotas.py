"""Testes das rotas do site (páginas, PDF e e-mail)."""
from app.api import ApiError
from app.services import email_service
from tests.dados import PRODUTO_BRUTO

CODIGO = PRODUTO_BRUTO["code"]


def texto(resposta):
    return resposta.get_data(as_text=True)


def test_pagina_inicial(client):
    resposta = client.get("/")

    assert resposta.status_code == 200
    assert "Descubra o que está no seu prato" in texto(resposta)
    assert "Dicas para uma alimentação equilibrada" in texto(resposta)


def test_busca_sem_termo_mostra_instrucao(client, cliente):
    resposta = client.get("/buscar")

    assert resposta.status_code == 200
    assert "Digite o nome de um alimento" in texto(resposta)
    assert cliente.buscas == []


def test_busca_com_termo_mostra_produtos(client, cliente):
    resposta = client.get("/buscar?q=aveia")

    assert resposta.status_code == 200
    assert "Aveia em flocos" in texto(resposta)
    assert cliente.buscas == [("aveia", 1, 12)]


def test_busca_com_erro_da_api_mostra_aviso_na_propria_pagina(client, cliente):
    cliente.erro = ApiError("Serviço fora do ar de teste")
    resposta = client.get("/buscar?q=aveia")

    assert resposta.status_code == 200
    assert "Serviço fora do ar de teste" in texto(resposta)


def test_busca_mostra_paginacao(client, cliente):
    cliente.total = 30
    cliente.paginas = 3
    resposta = client.get("/buscar?q=aveia&pagina=2")

    assert resposta.status_code == 200
    assert "Anterior" in texto(resposta)
    assert "Próxima" in texto(resposta)
    assert cliente.buscas == [("aveia", 2, 12)]


def test_busca_sem_resultados(client, cliente, monkeypatch):
    monkeypatch.setattr(cliente, "buscar", lambda termo, pagina=1, tamanho=12: {
        "total": 0, "pagina": 1, "paginas": 0, "produtos": [],
    })
    resposta = client.get("/buscar?q=xyz")

    # Sem produtos industrializados; a USDA (fake) ainda devolve um item in natura
    assert "Nenhum produto industrializado encontrado" in texto(resposta)


def test_pagina_do_alimento(client):
    resposta = client.get(f"/alimento/{CODIGO}")

    assert resposta.status_code == 200
    assert "Informações nutricionais" in texto(resposta)
    assert "66,3 g" in texto(resposta)
    assert "Baixar PDF" in texto(resposta)


def test_codigo_com_letras_da_404(client):
    assert client.get("/alimento/abc123").status_code == 404


def test_codigo_inexistente_da_404(client):
    assert client.get("/alimento/9999999999999").status_code == 404


def test_download_do_pdf(client):
    resposta = client.get(f"/alimento/{CODIGO}/pdf")

    assert resposta.status_code == 200
    assert resposta.mimetype == "application/pdf"
    assert "attachment" in resposta.headers["Content-Disposition"]
    assert "aveia-em-flocos.pdf" in resposta.headers["Content-Disposition"]
    assert resposta.get_data().startswith(b"%PDF")


def test_email_invalido_mostra_aviso(client):
    resposta = client.post(f"/alimento/{CODIGO}/email", data={"email": "nao-e-email"}, follow_redirects=True)

    assert "Informe um e-mail válido" in texto(resposta)


def test_email_sem_configuracao_mostra_aviso(client):
    resposta = client.post(f"/alimento/{CODIGO}/email", data={"email": "pessoa@exemplo.com"}, follow_redirects=True)

    assert resposta.status_code == 200
    assert "ainda não foi configurado" in texto(resposta)


def test_email_enviado_com_smtp_falso(client_com_email, monkeypatch):
    enviados = []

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
            enviados.append(mensagem)

    monkeypatch.setattr(email_service.smtplib, "SMTP", SMTPFalso)
    resposta = client_com_email.post(
        f"/alimento/{CODIGO}/email",
        data={"email": "pessoa@exemplo.com"},
        follow_redirects=True,
    )

    assert "Enviamos as informações para pessoa@exemplo.com" in texto(resposta)
    assert len(enviados) == 1
    anexos = list(enviados[0].iter_attachments())
    assert anexos[0].get_filename() == "aveia-em-flocos.pdf"


def test_erro_da_api_na_pagina_do_alimento_retorna_503(client, cliente):
    cliente.erro = ApiError("Fora do ar de teste")
    resposta = client.get(f"/alimento/{CODIGO}")

    assert resposta.status_code == 503
    assert "Serviço indisponível" in texto(resposta)


def test_pagina_inexistente_mostra_404_personalizado(client):
    resposta = client.get("/rota-que-nao-existe")

    assert resposta.status_code == 404
    assert "Página não encontrada" in texto(resposta)
