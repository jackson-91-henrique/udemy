"""Diagnóstico da configuração do pagamento (arquivo .env).

Usado pelo verificar_configuracao.py e pelo site, ao iniciar, para avisar quando uma
chave está no lugar errado. As chaves nunca aparecem inteiras nas mensagens.
"""
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import stripe
from dotenv import dotenv_values

from .payments import chave_valida

OK = "ok"
AVISO = "aviso"
ERRO = "erro"

SECRET_KEY_PADRAO = "troque-esta-chave-em-producao"
_LINHA_VARIAVEL = re.compile(r"^\s*[A-Za-z_][A-Za-z0-9_]*\s*=")
_PARECE_CHAVE = re.compile(r"^\s*(sk|pk|rk)_(test|live)_|^\s*whsec_")


@dataclass(frozen=True)
class Achado:
    nivel: str
    assunto: str
    detalhe: str


def mascarar(valor: Optional[str]) -> str:
    """Mostra só o começo e o fim de uma chave. Ex.: sk_test...n4."""
    if not valor:
        return "(vazio)"
    if len(valor) <= 12:
        return "***"
    return f"{valor[:7]}...{valor[-4:]}"


def ler_arquivo_env(caminho) -> Tuple[Dict[str, str], List[Tuple[int, str]]]:
    """Lê o .env como o site lê e devolve também as linhas que não foram entendidas."""
    caminho = Path(caminho)
    if not caminho.exists():
        return {}, []
    try:
        texto = caminho.read_text(encoding="utf-8-sig")
        codificacao = "utf-8-sig"
    except UnicodeDecodeError:
        texto = caminho.read_text(encoding="cp1252")
        codificacao = "cp1252"

    invalidas = []
    for numero, linha in enumerate(texto.splitlines(), start=1):
        limpa = linha.strip()
        if not limpa or limpa.startswith("#"):
            continue
        if not _LINHA_VARIAVEL.match(linha):
            invalidas.append((numero, limpa))

    valores = {chave: (valor or "") for chave, valor in dotenv_values(caminho, encoding=codificacao).items()}
    return valores, invalidas


def _consultar_stripe(chave: str):
    conta = stripe.Account.retrieve(api_key=chave)
    return {
        "details_submitted": bool(conta.get("details_submitted")),
        "charges_enabled": bool(conta.get("charges_enabled")),
        "payouts_enabled": bool(conta.get("payouts_enabled")),
    }


def _consulta_online(chave: str, consultar: Callable) -> List[Achado]:
    """Consulta a conta. Na conta de TESTE, cadastro incompleto não bloqueia os testes:
    os cartões de teste funcionam mesmo assim. Só a conta REAL precisa estar ativada."""
    real = chave.startswith("sk_live_")
    try:
        conta = consultar(chave)
    except stripe.AuthenticationError:
        return [Achado(ERRO, "Conta Stripe", "o Stripe recusou a chave. Ela está incompleta, revogada ou é de outra conta.")]
    except Exception as erro:
        return [Achado(AVISO, "Conta Stripe", f"não foi possível consultar o Stripe agora ({type(erro).__name__}). Verifique a internet.")]

    achados = []
    if conta.get("details_submitted"):
        achados.append(Achado(OK, "Conta Stripe", "cadastro da conta enviado ao Stripe"))
    elif real:
        achados.append(Achado(ERRO, "Conta Stripe", "cadastro incompleto. Preencha os dados da empresa no painel antes de cobrar de verdade."))
    else:
        achados.append(Achado(AVISO, "Conta Stripe", "conta de teste sem cadastro completo. Isso NÃO impede os testes com cartões de teste."))

    if conta.get("charges_enabled"):
        achados.append(Achado(OK, "Conta Stripe", "a conta pode receber cobranças"))
    elif real:
        achados.append(Achado(ERRO, "Conta Stripe", "a conta ainda não pode receber cobranças reais. Termine a ativação no painel."))
    else:
        achados.append(Achado(AVISO, "Conta Stripe", "cobranças de teste funcionam mesmo sem a ativação da conta de teste."))

    if conta.get("payouts_enabled"):
        achados.append(Achado(OK, "Conta Stripe", "a conta pode receber repasses para a conta bancária"))
    elif real:
        achados.append(Achado(AVISO, "Conta Stripe", "a conta ainda não recebe repasses. Verifique a conta bancária no painel."))
    return achados


def diagnosticar(
    valores: Dict[str, str],
    linhas_invalidas=(),
    consulta_online: bool = False,
    consultar: Optional[Callable] = None,
) -> List[Achado]:
    achados: List[Achado] = []

    for numero, texto in linhas_invalidas:
        if _PARECE_CHAVE.match(texto):
            detalhe = (
                f"linha {numero} parece uma chave colada sem o nome da variável ({mascarar(texto)}). "
                "Ela será ignorada. Coloque no formato NOME=valor."
            )
        else:
            detalhe = f"linha {numero} não é NOME=valor nem comentário (#). Ela será ignorada: {texto[:60]}"
        achados.append(Achado(ERRO, "Linha inválida no .env", detalhe))

    ambiente = (valores.get("APP_ENV") or "desenvolvimento").strip().lower()
    producao = ambiente == "producao"
    if ambiente not in ("desenvolvimento", "producao"):
        achados.append(Achado(ERRO, "APP_ENV", f"valor '{ambiente}' inválido. Use desenvolvimento ou producao."))

    segredo = (valores.get("SECRET_KEY") or "").strip()
    if not segredo or segredo == SECRET_KEY_PADRAO or segredo.startswith("troque"):
        nivel = ERRO if producao else AVISO
        achados.append(Achado(
            nivel,
            "SECRET_KEY",
            "usando o valor padrão. Gere uma chave com: python -c \"import secrets; print(secrets.token_urlsafe(32))\" "
            "e cole no .env.",
        ))
    else:
        achados.append(Achado(OK, "SECRET_KEY", "definida"))

    chave = (valores.get("STRIPE_SECRET_KEY") or "").strip()
    if not chave:
        achados.append(Achado(ERRO, "STRIPE_SECRET_KEY", "está vazia. Cole a chave secreta, que começa com sk_test_."))
    elif chave.startswith("pk_"):
        achados.append(Achado(ERRO, "STRIPE_SECRET_KEY", f"esta é a chave PUBLICÁVEL ({mascarar(chave)}). A secreta começa com sk_test_ ou sk_live_."))
    elif not chave_valida(chave):
        achados.append(Achado(ERRO, "STRIPE_SECRET_KEY", f"formato inválido ({mascarar(chave)}). Ela começa com sk_test_ ou sk_live_, sem espaços."))
    elif chave.startswith("sk_live_"):
        achados.append(Achado(OK, "STRIPE_SECRET_KEY", f"modo REAL ({mascarar(chave)}). Cobranças reais serão feitas."))
        if not producao:
            achados.append(Achado(ERRO, "STRIPE_SECRET_KEY", "chave REAL em ambiente de desenvolvimento. Troque por sk_test_ agora, para não cobrar por engano."))
    else:
        achados.append(Achado(OK, "STRIPE_SECRET_KEY", f"modo de teste ({mascarar(chave)}). Nenhuma cobrança real é feita."))
        if producao:
            achados.append(Achado(ERRO, "STRIPE_SECRET_KEY", "produção com chave de TESTE. Nenhum pagamento real será feito."))

    webhook = (valores.get("STRIPE_WEBHOOK_SECRET") or "").strip()
    if not webhook:
        nivel = ERRO if producao else AVISO
        achados.append(Achado(nivel, "STRIPE_WEBHOOK_SECRET", "vazio. Sem ele o site não recebe as confirmações do Stripe. Use o valor do stripe listen (teste) ou do endpoint no painel (produção)."))
    elif webhook.startswith("pk_"):
        achados.append(Achado(ERRO, "STRIPE_WEBHOOK_SECRET", f"está com a chave PUBLICÁVEL ({mascarar(webhook)}). O segredo do webhook começa com whsec_. Use o valor mostrado pelo stripe listen."))
    elif not webhook.startswith("whsec_"):
        achados.append(Achado(ERRO, "STRIPE_WEBHOOK_SECRET", f"formato inválido ({mascarar(webhook)}). Ele começa com whsec_."))
    else:
        achados.append(Achado(OK, "STRIPE_WEBHOOK_SECRET", f"formato correto ({mascarar(webhook)})"))

    site = (valores.get("SITE_URL") or "").strip()
    if producao:
        if site.startswith("https://"):
            achados.append(Achado(OK, "SITE_URL", site))
        else:
            achados.append(Achado(ERRO, "SITE_URL", "em produção precisa começar com https://, por exemplo https://loja.exemplo.com."))
    elif site and not site.startswith(("http://", "https://")):
        achados.append(Achado(AVISO, "SITE_URL", "sem http:// ou https://. Ele só é usado em produção."))

    demo = (valores.get("CARREGAR_CATALOGO_DEMO") or "").strip()
    if producao and demo == "1":
        achados.append(Achado(AVISO, "CARREGAR_CATALOGO_DEMO", "ligado em produção: as ilustrações de exemplo seriam criadas. Use 0 e cadastre as fotos reais com gerenciar_catalogo.py."))

    if consulta_online and chave_valida(chave):
        achados.extend(_consulta_online(chave, consultar or _consultar_stripe))

    return achados


def diagnosticar_fuso(fuso: str) -> Achado:
    """Confere se o fuso dos horários existe neste computador.

    No Windows, o Python não traz a base de fusos do sistema. Sem o pacote tzdata (que está no
    requirements.txt), America/Sao_Paulo não é encontrado e o site não inicia.
    """
    try:
        ZoneInfo(fuso)
    except Exception:
        return Achado(
            ERRO,
            "FUSO_HORARIO",
            f"'{fuso}' não encontrado. Se o nome estiver certo, falta o pacote tzdata: "
            "rode python -m pip install -r requirements.txt. Sem isso o site não inicia.",
        )
    return Achado(OK, "FUSO_HORARIO", f"{fuso} disponível. Os horários dos pedidos aparecem nesse fuso.")


def diagnosticar_cli(encontrado_no_path: bool, caminho: Optional[str] = None) -> Achado:
    """O Stripe CLI só serve para pegar o whsec_ (stripe listen). Sem ele, os cartões funcionam."""
    if encontrado_no_path:
        return Achado(OK, "Stripe CLI", "instalado e encontrado nesta janela")
    if caminho:
        return Achado(
            AVISO,
            "Stripe CLI",
            "instalado, mas esta janela não enxerga o programa (o PATH é antigo). "
            "Use: python configurar_webhook.py. Ou feche o PyCharm e abra de novo.",
        )
    return Achado(
        AVISO,
        "Stripe CLI",
        "não instalado nesta máquina. Instale com: winget install Stripe.StripeCLI",
    )


_CHAVE_PUBLICAVEL = re.compile(r"pk_(?:test|live)_[A-Za-z0-9]{20,}")


def achar_chaves_publicaveis(caminho) -> List[int]:
    """Linhas com uma chave publicável de verdade (mesmo comentada). Textos como '(pk_)' não contam."""
    caminho = Path(caminho)
    if not caminho.exists():
        return []
    texto = caminho.read_text(encoding="utf-8-sig", errors="replace")
    return [n for n, linha in enumerate(texto.splitlines(), start=1) if _CHAVE_PUBLICAVEL.search(linha)]


def tem_erro(achados: List[Achado]) -> bool:
    return any(a.nivel == ERRO for a in achados)


_SIMBOLO = {OK: "[OK]   ", AVISO: "[AVISO]", ERRO: "[ERRO] "}


def formatar(achados: List[Achado]) -> str:
    linhas = ["Verificação da configuração", ""]
    for a in achados:
        linhas.append(f"{_SIMBOLO[a.nivel]} {a.assunto}: {a.detalhe}")
    erros = sum(1 for a in achados if a.nivel == ERRO)
    avisos = sum(1 for a in achados if a.nivel == AVISO)
    linhas.append("")
    if erros:
        linhas.append(f"Resumo: {erros} erro(s), {avisos} aviso(s). Corrija os erros antes de testar pagamentos.")
    else:
        linhas.append(f"Resumo: nenhum erro, {avisos} aviso(s).")
        if any(a.assunto == "STRIPE_SECRET_KEY" and a.nivel == OK and "modo de teste" in a.detalhe for a in achados):
            linhas.append("Pronto para testar com os cartões de teste: rode python run.py e compre no site.")
    return "\n".join(linhas)
