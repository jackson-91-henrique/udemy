"""Verifica o arquivo .env antes de testar pagamentos ou publicar o site.

    python verificar_configuracao.py              verifica o .env (sem internet)
    python verificar_configuracao.py --online     também consulta a conta no Stripe
    python verificar_configuracao.py --arquivo X  verifica outro arquivo

Não mostra as chaves inteiras. O código de saída é 1 quando há erros.
"""
import argparse
import shutil
import sys
from pathlib import Path

from app.diagnostico import (
    AVISO,
    Achado,
    achar_chaves_publicaveis,
    diagnosticar,
    diagnosticar_cli,
    diagnosticar_fuso,
    formatar,
    ler_arquivo_env,
    tem_erro,
)
from app.stripe_cli import localizar_stripe


def main() -> int:
    parser = argparse.ArgumentParser(description="Verifica a configuração de pagamento do .env.")
    parser.add_argument("--arquivo", default=".env", help="arquivo a verificar (padrão: .env)")
    parser.add_argument("--online", action="store_true", help="consulta a conta no Stripe (precisa de internet)")
    args = parser.parse_args()

    caminho = Path(args.arquivo)
    if not caminho.exists():
        print(f"Arquivo {caminho} não encontrado.")
        print("Crie com: Copy-Item .env.example .env")
        return 1

    valores, invalidas = ler_arquivo_env(caminho)
    achados = diagnosticar(valores, invalidas, consulta_online=args.online)
    for numero in achar_chaves_publicaveis(caminho):
        achados.append(Achado(
            AVISO,
            "Chave publicável no arquivo",
            f"linha {numero} contém uma chave pk_ (mesmo comentada). Apague essa linha: a chave publicável não serve aqui.",
        ))
    fuso = (valores.get("FUSO_HORARIO") or "").strip() or "America/Sao_Paulo"
    achados.append(diagnosticar_fuso(fuso))
    achados.append(diagnosticar_cli(shutil.which("stripe") is not None, localizar_stripe()))
    print(formatar(achados))
    return 1 if tem_erro(achados) else 0


if __name__ == "__main__":
    sys.exit(main())
