"""Diagnóstico do .env: detecta chaves trocadas, linhas soltas e configurações incompletas."""
import stripe

from app.diagnostico import (
    ERRO,
    OK,
    AVISO,
    diagnosticar,
    formatar,
    ler_arquivo_env,
    mascarar,
    tem_erro,
)

CHAVE_TESTE = "sk_test_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4"
CHAVE_LIVE = "sk_live_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4"
CHAVE_PUBLICAVEL = "pk_test_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4"
WEBHOOK = "whsec_" + "a1b2c3d4e5f6g7h8i9j0k1l2m3n4"


def _base(**extra):
    valores = {
        "APP_ENV": "desenvolvimento",
        "SECRET_KEY": "chave-propria-do-projeto",
        "STRIPE_SECRET_KEY": CHAVE_TESTE,
        "STRIPE_WEBHOOK_SECRET": WEBHOOK,
        "SITE_URL": "",
    }
    valores.update(extra)
    return valores


def _assuntos(achados, nivel):
    return [a.assunto for a in achados if a.nivel == nivel]


def test_configuracao_de_teste_completa_nao_tem_erro():
    assert not tem_erro(diagnosticar(_base()))


def test_chave_publicavel_no_lugar_do_segredo_do_webhook_e_erro():
    achados = diagnosticar(_base(STRIPE_WEBHOOK_SECRET=CHAVE_PUBLICAVEL))
    assert "STRIPE_WEBHOOK_SECRET" in _assuntos(achados, ERRO)
    assert tem_erro(achados)


def test_chave_publicavel_no_lugar_da_secreta_e_erro():
    achados = diagnosticar(_base(STRIPE_SECRET_KEY=CHAVE_PUBLICAVEL))
    assert "STRIPE_SECRET_KEY" in _assuntos(achados, ERRO)


def test_webhook_vazio_e_aviso_em_desenvolvimento():
    achados = diagnosticar(_base(STRIPE_WEBHOOK_SECRET=""))
    assert "STRIPE_WEBHOOK_SECRET" in _assuntos(achados, AVISO)
    assert not tem_erro(achados)


def test_webhook_vazio_e_erro_em_producao():
    achados = diagnosticar(_base(APP_ENV="producao", STRIPE_SECRET_KEY=CHAVE_LIVE, SITE_URL="https://loja.exemplo.com", SECRET_KEY="x" * 40, STRIPE_WEBHOOK_SECRET=""))
    assert "STRIPE_WEBHOOK_SECRET" in _assuntos(achados, ERRO)


def test_chave_live_em_desenvolvimento_e_erro():
    achados = diagnosticar(_base(STRIPE_SECRET_KEY=CHAVE_LIVE))
    assert any(a.nivel == ERRO and "desenvolvimento" in a.detalhe for a in achados)


def test_producao_com_chave_de_teste_e_erro():
    achados = diagnosticar(_base(APP_ENV="producao", SITE_URL="https://loja.exemplo.com", SECRET_KEY="x" * 40))
    assert any(a.nivel == ERRO and "teste" in a.detalhe.lower() for a in achados)


def test_producao_exige_site_url_https():
    achados = diagnosticar(_base(APP_ENV="producao", STRIPE_SECRET_KEY=CHAVE_LIVE, SECRET_KEY="x" * 40, SITE_URL="http://loja.exemplo.com"))
    assert "SITE_URL" in _assuntos(achados, ERRO)


def test_app_env_invalido_e_erro():
    achados = diagnosticar(_base(APP_ENV="teste"))
    assert "APP_ENV" in _assuntos(achados, ERRO)


def test_secret_key_padrao_em_producao_e_erro():
    achados = diagnosticar(_base(APP_ENV="producao", STRIPE_SECRET_KEY=CHAVE_LIVE, SITE_URL="https://loja.exemplo.com", SECRET_KEY="troque-esta-chave-em-producao"))
    assert "SECRET_KEY" in _assuntos(achados, ERRO)


def test_linha_de_texto_livre_no_env_e_erro(tmp_path):
    arquivo = tmp_path / ".env"
    arquivo.write_text(f"STRIPE_SECRET_KEY={CHAVE_TESTE}\n#chave secreta\nnesse foi posto essa chave\n", encoding="utf-8")
    valores, invalidas = ler_arquivo_env(arquivo)
    assert invalidas == [(3, "nesse foi posto essa chave")]
    assert valores["STRIPE_SECRET_KEY"] == CHAVE_TESTE
    achados = diagnosticar(valores, invalidas)
    assert any(a.nivel == ERRO and a.assunto == "Linha inválida no .env" for a in achados)


def test_chave_colada_sem_nome_nunca_aparece_inteira(tmp_path):
    arquivo = tmp_path / ".env"
    arquivo.write_text(CHAVE_PUBLICAVEL + "\n", encoding="utf-8")
    valores, invalidas = ler_arquivo_env(arquivo)
    texto = formatar(diagnosticar(valores, invalidas))
    assert CHAVE_PUBLICAVEL not in texto
    assert "parece uma chave colada" in texto


def test_mascara_nunca_mostra_a_chave_inteira():
    assert mascarar(CHAVE_TESTE) != CHAVE_TESTE
    assert CHAVE_TESTE not in mascarar(CHAVE_TESTE)
    assert mascarar("") == "(vazio)"


def test_arquivo_com_bom_e_lido(tmp_path):
    arquivo = tmp_path / ".env"
    arquivo.write_bytes("\ufeffSTRIPE_WEBHOOK_SECRET=".encode("utf-8") + WEBHOOK.encode("utf-8") + b"\n")
    valores, invalidas = ler_arquivo_env(arquivo)
    assert valores.get("STRIPE_WEBHOOK_SECRET") == WEBHOOK
    assert invalidas == []


def test_arquivo_inexistente_devolve_vazio(tmp_path):
    valores, invalidas = ler_arquivo_env(tmp_path / "nao-existe.env")
    assert valores == {} and invalidas == []


def test_consulta_online_com_conta_pronta():
    def consultar(chave):
        return {"details_submitted": True, "charges_enabled": True, "payouts_enabled": True}

    achados = diagnosticar(_base(), consulta_online=True, consultar=consultar)
    assert not tem_erro(achados)
    assert any(a.nivel == OK and "pode receber cobranças" in a.detalhe for a in achados)


def test_consulta_online_com_cadastro_incompleto_na_conta_real_e_erro():
    def consultar(chave):
        return {"details_submitted": False, "charges_enabled": False, "payouts_enabled": False}

    achados = diagnosticar(_base(STRIPE_SECRET_KEY=CHAVE_LIVE), consulta_online=True, consultar=consultar)
    assert any(a.nivel == ERRO and a.assunto == "Conta Stripe" for a in achados)


def test_consulta_online_com_chave_recusada_e_erro():
    def consultar(chave):
        raise stripe.AuthenticationError("Invalid API Key provided")

    achados = diagnosticar(_base(), consulta_online=True, consultar=consultar)
    assert any(a.nivel == ERRO and a.assunto == "Conta Stripe" for a in achados)


def test_consulta_online_sem_internet_e_aviso():
    def consultar(chave):
        raise ConnectionError("sem rede")

    achados = diagnosticar(_base(), consulta_online=True, consultar=consultar)
    assert not tem_erro(achados)
    assert any(a.nivel == AVISO and a.assunto == "Conta Stripe" for a in achados)


def test_consulta_online_nao_roda_sem_chave_valida():
    chamadas = []

    def consultar(chave):
        chamadas.append(chave)
        return {}

    diagnosticar(_base(STRIPE_SECRET_KEY="sk_test_cole_sua_chave_aqui"), consulta_online=True, consultar=consultar)
    assert chamadas == []


def test_formatar_mostra_resumo_e_nunca_a_chave():
    achados = diagnosticar(_base(STRIPE_WEBHOOK_SECRET=CHAVE_PUBLICAVEL))
    texto = formatar(achados)
    assert "Resumo" in texto
    assert CHAVE_PUBLICAVEL not in texto
    assert CHAVE_TESTE not in texto


def test_secret_key_de_modelo_nao_conta_como_definida():
    achados = diagnosticar(_base(SECRET_KEY="troque-por-uma-chave-longa-e-aleatoria"))
    assert any(a.assunto == "SECRET_KEY" and a.nivel == AVISO for a in achados)


def test_resumo_indica_que_esta_pronto_para_cartoes_de_teste():
    texto = formatar(diagnosticar(_base(STRIPE_WEBHOOK_SECRET="")))
    assert "Pronto para testar com os cartões de teste" in texto


def test_chave_publicavel_comentada_no_arquivo_e_apontada(tmp_path):
    """Print: '#STRIPE_WEBHOOK_SECRET=pk_test_...' ficou no .env como comentário."""
    from app.diagnostico import achar_chaves_publicaveis

    arquivo = tmp_path / ".env"
    arquivo.write_text(
        "STRIPE_SECRET_KEY=sk_test_x\n"
        "# NÃO use a chave publicável (pk_) aqui.\n"
        "#STRIPE_WEBHOOK_SECRET=pk_test_51Us3xJPSldOcU0LlPIaw3rlyc\n",
        encoding="utf-8",
    )
    # linha 2 é só um texto de instrução (contém "pk_" mas não é uma chave): não conta
    assert achar_chaves_publicaveis(arquivo) == [3]


def test_catalogo_de_demonstracao_ligado_em_producao_e_aviso():
    achados = diagnosticar(_base(APP_ENV="producao", STRIPE_SECRET_KEY=CHAVE_LIVE, SITE_URL="https://loja.exemplo.com", SECRET_KEY="x" * 40, CARREGAR_CATALOGO_DEMO="1"))
    assert any(a.assunto == "CARREGAR_CATALOGO_DEMO" and a.nivel == AVISO for a in achados)


def test_catalogo_desligado_em_producao_nao_avisa():
    achados = diagnosticar(_base(APP_ENV="producao", STRIPE_SECRET_KEY=CHAVE_LIVE, SITE_URL="https://loja.exemplo.com", SECRET_KEY="x" * 40, CARREGAR_CATALOGO_DEMO="0"))
    assert not any(a.assunto == "CARREGAR_CATALOGO_DEMO" for a in achados)
