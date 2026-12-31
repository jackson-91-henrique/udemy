"""Stripe CLI fora do PATH, gravação do segredo do webhook e o comando stripe listen."""
import socket
import stat
import sys

import pytest

from app.stripe_cli import candidatos, extrair_whsec, gravar_variavel, localizar_stripe, site_esta_no_ar


def test_extrai_o_whsec_da_linha_do_stripe_listen():
    linha = "Ready! Your webhook signing secret is 'whsec_abc123XYZ' (^C to quit)\n"
    assert extrair_whsec(linha) == "whsec_abc123XYZ"


def test_linha_sem_segredo_ou_com_chave_publicavel_nao_gera_segredo():
    assert extrair_whsec("2026-12-30 Ready! Waiting for events") is None
    assert extrair_whsec("STRIPE_WEBHOOK_SECRET=pk_test_51Us3xJPSldOc") is None


def test_grava_o_segredo_sem_apagar_comentarios(tmp_path):
    arquivo = tmp_path / ".env"
    arquivo.write_text(
        "STRIPE_SECRET_KEY=sk_test_x\n"
        "#STRIPE_WEBHOOK_SECRET=pk_test_antigo\n"
        "\n"
        "#SECRET_KEY= comentario\n",
        encoding="utf-8",
    )
    gravar_variavel(arquivo, "STRIPE_WEBHOOK_SECRET", "whsec_novo")
    texto = arquivo.read_text(encoding="utf-8")
    assert "STRIPE_WEBHOOK_SECRET=whsec_novo" in texto.splitlines()
    assert "#STRIPE_WEBHOOK_SECRET=pk_test_antigo" in texto  # comentário preservado
    assert "STRIPE_SECRET_KEY=sk_test_x" in texto
    assert texto.endswith("\n")


def test_troca_a_linha_ativa_existente(tmp_path):
    arquivo = tmp_path / ".env"
    arquivo.write_text("STRIPE_WEBHOOK_SECRET=\nAPP_ENV=desenvolvimento\n", encoding="utf-8")
    gravar_variavel(arquivo, "STRIPE_WEBHOOK_SECRET", "whsec_1")
    linhas = arquivo.read_text(encoding="utf-8").splitlines()
    assert linhas.count("STRIPE_WEBHOOK_SECRET=whsec_1") == 1
    assert "APP_ENV=desenvolvimento" in linhas


def test_le_arquivo_com_bom_ao_gravar(tmp_path):
    arquivo = tmp_path / ".env"
    arquivo.write_bytes("\ufeffSTRIPE_SECRET_KEY=sk_test_x\n".encode("utf-8"))
    gravar_variavel(arquivo, "STRIPE_WEBHOOK_SECRET", "whsec_bom")
    texto = arquivo.read_text(encoding="utf-8")
    assert "STRIPE_SECRET_KEY=sk_test_x" in texto
    assert "STRIPE_WEBHOOK_SECRET=whsec_bom" in texto


def test_encontra_o_stripe_na_pasta_do_winget_quando_o_path_esta_antigo(tmp_path):
    """Caso real: winget instalou, mas o PATH da janela não foi atualizado."""
    pacote = tmp_path / "Microsoft" / "WinGet" / "Packages" / "Stripe.StripeCLI_Microsoft.Winget.Source_8wekyb3d8bbwe"
    pacote.mkdir(parents=True)
    programa = pacote / "stripe.exe"
    programa.write_text("x")
    encontrado = localizar_stripe(ambiente={"LOCALAPPDATA": str(tmp_path)}, which=lambda nome: None)
    assert encontrado == str(programa)


def test_prefere_o_atalho_do_winget_quando_existe(tmp_path):
    links = tmp_path / "Microsoft" / "WinGet" / "Links"
    links.mkdir(parents=True)
    atalho = links / "stripe.exe"
    atalho.write_text("x")
    pacote = tmp_path / "Microsoft" / "WinGet" / "Packages" / "Stripe.StripeCLI_x"
    pacote.mkdir(parents=True)
    (pacote / "stripe.exe").write_text("x")
    assert candidatos({"LOCALAPPDATA": str(tmp_path)})[0] == str(atalho)


def test_usa_o_path_quando_o_stripe_esta_nele(tmp_path):
    assert localizar_stripe(ambiente={}, which=lambda nome: "C:\\x\\stripe.exe") == "C:\\x\\stripe.exe"


def test_sem_stripe_em_lugar_nenhum_devolve_none(tmp_path):
    assert localizar_stripe(ambiente={"LOCALAPPDATA": str(tmp_path)}, which=lambda nome: None) is None


def test_site_fora_do_ar_e_detectado():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        porta_livre = s.getsockname()[1]
    assert site_esta_no_ar(porta_livre) is False


@pytest.mark.skipif(sys.platform == "win32", reason="simula o stripe com um script de shell")
def test_executar_listen_grava_o_segredo_quando_o_stripe_imprime_o_whsec(tmp_path):
    from configurar_webhook import executar_listen

    script = tmp_path / "stripe"
    script.write_text(
        "#!/bin/sh\n"
        "echo \"Ready! Your webhook signing secret is 'whsec_FAKE_TESTE_123' (^C to quit)\"\n"
        "exit 0\n",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    arquivo_env = tmp_path / ".env"
    arquivo_env.write_text("STRIPE_SECRET_KEY=sk_test_x\n", encoding="utf-8")

    codigo, gravado = executar_listen(str(script), arquivo_env)
    assert codigo == 0
    assert gravado is True
    assert "STRIPE_WEBHOOK_SECRET=whsec_FAKE_TESTE_123" in arquivo_env.read_text(encoding="utf-8")


@pytest.mark.skipif(sys.platform == "win32", reason="simula o stripe com um script de shell")
def test_obter_segredo_usa_o_print_secret(tmp_path):
    from configurar_webhook import obter_segredo

    script = tmp_path / "stripe"
    script.write_text(
        "#!/bin/sh\n"
        "if [ \"$2\" = \"--print-secret\" ]; then\n"
        "  echo \"whsec_PRINT_TESTE_987\"\n"
        "  exit 0\n"
        "fi\n"
        "exit 1\n",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    segredo, _ = obter_segredo(str(script))
    assert segredo == "whsec_PRINT_TESTE_987"


@pytest.mark.skipif(sys.platform == "win32", reason="simula o stripe com um script de shell")
def test_obter_segredo_sem_login_devolve_none_com_a_mensagem(tmp_path):
    from configurar_webhook import obter_segredo

    script = tmp_path / "stripe"
    script.write_text(
        "#!/bin/sh\n"
        "echo 'You have not configured API keys yet. Run stripe login.'\n"
        "exit 1\n",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    segredo, saida = obter_segredo(str(script))
    assert segredo is None
    assert "not configured" in saida
