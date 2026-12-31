"""Liga o site ao Stripe para receber as confirmações de pagamento (modo de teste).

Use com o site rodando em OUTRA aba ou janela (python run.py).

    python configurar_webhook.py --login     primeira vez: entra na sua conta do Stripe
    python configurar_webhook.py             pega o segredo whsec_, grava no .env e encaminha os eventos

Não depende do PATH do Windows: procura o stripe.exe nas pastas onde o winget instala.
Deixe esta aba aberta enquanto testa. Para parar, use Ctrl + C.
"""
import argparse
import subprocess
import sys
from pathlib import Path

from app.stripe_cli import extrair_whsec, gravar_variavel, localizar_stripe, site_esta_no_ar

RAIZ = Path(__file__).resolve().parent
ARQUIVO_ENV = RAIZ / ".env"
PORTA = 5000
COMANDO_LISTEN = ["listen", "--forward-to", f"localhost:{PORTA}/stripe/webhook"]


def obter_segredo(caminho_stripe: str):
    """Pede ao Stripe CLI só o segredo (stripe listen --print-secret). Devolve (segredo ou None, saída)."""
    try:
        resultado = subprocess.run(
            [caminho_stripe, "listen", "--print-secret"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
    except subprocess.TimeoutExpired:
        return None, "O Stripe CLI demorou demais para responder."
    texto = (resultado.stdout or "") + (resultado.stderr or "")
    for linha in texto.splitlines():
        segredo = extrair_whsec(linha)
        if segredo:
            return segredo, texto
    return None, texto


def executar_listen(caminho_stripe: str, arquivo_env: Path, gravar: bool = True):
    """Encaminha os eventos ao site. Se gravar=True, também grava o whsec_ que aparecer na saída."""
    processo = subprocess.Popen(
        [caminho_stripe, *COMANDO_LISTEN],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )
    gravado = False
    try:
        for linha in processo.stdout:
            print(linha, end="", flush=True)
            if gravar and not gravado:
                segredo = extrair_whsec(linha)
                if segredo:
                    gravar_variavel(arquivo_env, "STRIPE_WEBHOOK_SECRET", segredo)
                    gravado = True
        codigo = processo.wait()
    except KeyboardInterrupt:
        processo.terminate()
        try:
            processo.wait(timeout=5)
        except subprocess.TimeoutExpired:
            processo.kill()
        codigo = 0
    finally:
        processo.stdout.close()
    return codigo, gravado


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Conecta o site ao Stripe para receber os eventos de pagamento.")
    parser.add_argument("--login", action="store_true", help="entra na sua conta do Stripe (primeira vez)")
    args = parser.parse_args(argv)

    caminho = localizar_stripe()
    if caminho is None:
        print("Não encontrei o Stripe CLI neste computador.")
        print("Instale com:  winget install Stripe.StripeCLI")
        print("Depois rode este comando de novo.")
        return 1
    print(f"Stripe CLI encontrado em: {caminho}")

    if args.login:
        print("Vou abrir o login do Stripe CLI.")
        print("Quando aparecer 'Press enter to open the browser', pressione Enter NESTA janela.")
        print("Depois confirme o código no navegador e volte aqui.\n", flush=True)
        return subprocess.call([caminho, "login"])

    if not ARQUIVO_ENV.exists():
        print("Não encontrei o arquivo .env. Crie com:  Copy-Item .env.example .env")
        return 1

    segredo, saida = obter_segredo(caminho)
    if segredo is None:
        print("Não consegui pegar o segredo do Stripe CLI. Resposta do programa:")
        print(saida.strip() or "(sem resposta)")
        print("\nSe a resposta falar em login, rode antes:  python configurar_webhook.py --login")
        return 1
    gravar_variavel(ARQUIVO_ENV, "STRIPE_WEBHOOK_SECRET", segredo)
    print(f"[OK] Segredo do webhook gravado no .env ({segredo[:10]}...).")
    print("     Se o site já estava rodando, reinicie-o: Ctrl + C na aba do site, depois python run.py.\n", flush=True)

    if not site_esta_no_ar(PORTA):
        print("Aviso: o site não está rodando. Em outra aba, rode:  python run.py")
        print("Os eventos só chegam ao site quando ele está no ar.\n", flush=True)

    codigo, _ = executar_listen(caminho, ARQUIVO_ENV, gravar=False)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
