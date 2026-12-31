"""Casos reais do usuário, reproduzidos a partir das saídas do PowerShell e dos prints."""
from app.diagnostico import AVISO, ERRO, diagnosticar, diagnosticar_cli

CHAVE_TESTE = "sk_test_" + "51Us3xJPSldOcU0LlA1b2C3d4E5f6G7h8I9j"
CHAVE_PUBLICAVEL = "pk_test_" + "51Us3xJPSldOcU0LlA1b2C3d4E5f6G7h8I9j"
CHAVE_LIVE = "sk_live_" + "51Us3xJPSldOcU0LlA1b2C3d4E5f6G7h8I9j"


def _base(**extra):
    valores = {
        "APP_ENV": "desenvolvimento",
        "SECRET_KEY": "chave-propria-do-projeto",
        "STRIPE_SECRET_KEY": CHAVE_TESTE,
        "STRIPE_WEBHOOK_SECRET": "",
        "SITE_URL": "",
    }
    valores.update(extra)
    return valores


def test_conta_de_teste_incompleta_nao_bloqueia_os_testes():
    """No print, a conta de TESTE aparecia com cadastro incompleto e o verificador dava ERRO.
    Os cartões de teste funcionaram nessa mesma conta, então isso não pode ser erro."""
    def consultar(chave):
        return {"details_submitted": False, "charges_enabled": False, "payouts_enabled": False}

    achados = diagnosticar(_base(), consulta_online=True, consultar=consultar)
    assert not any(a.nivel == ERRO for a in achados)


def test_conta_real_incompleta_e_erro():
    def consultar(chave):
        return {"details_submitted": False, "charges_enabled": False, "payouts_enabled": False}

    achados = diagnosticar(_base(STRIPE_SECRET_KEY=CHAVE_LIVE, APP_ENV="producao", SITE_URL="https://loja.exemplo.com", SECRET_KEY="x" * 40), consulta_online=True, consultar=consultar)
    assert any(a.nivel == ERRO and a.assunto == "Conta Stripe" for a in achados)


def test_chave_publicavel_no_webhook_e_erro_mesmo_com_o_resto_certo():
    """Print: STRIPE_WEBHOOK_SECRET=pk_test_... (chave publicável copiada no lugar errado)."""
    achados = diagnosticar(_base(STRIPE_WEBHOOK_SECRET=CHAVE_PUBLICAVEL))
    assert any(a.nivel == ERRO and a.assunto == "STRIPE_WEBHOOK_SECRET" for a in achados)


def test_webhook_vazio_nao_impede_os_testes_de_cartao():
    """Sem o stripe CLI não há whsec_. Os cartões de teste continuam funcionando, pois a
    confirmação também acontece na volta ao site. Por isso é só um aviso."""
    achados = diagnosticar(_base(STRIPE_WEBHOOK_SECRET=""))
    assert not any(a.nivel == ERRO for a in achados)
    assert any(a.nivel == AVISO and a.assunto == "STRIPE_WEBHOOK_SECRET" for a in achados)


def test_stripe_cli_instalado_fora_do_path_e_aviso_com_orientacao():
    """Print: 'stripe' não reconhecido depois do winget, mas o programa existe na pasta do winget."""
    achado = diagnosticar_cli(False, "C:\\Users\\x\\WinGet\\Links\\stripe.exe")
    assert achado.nivel == AVISO
    assert "configurar_webhook.py" in achado.detalhe
    assert "PyCharm" in achado.detalhe


def test_stripe_cli_nao_instalado_indica_o_winget():
    achado = diagnosticar_cli(False, None)
    assert achado.nivel == AVISO
    assert "winget install Stripe.StripeCLI" in achado.detalhe


def test_stripe_cli_encontrado_e_ok():
    assert diagnosticar_cli(True).nivel == "ok"
