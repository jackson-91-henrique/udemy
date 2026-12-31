"""Inicia o App Escrita no navegador.

Uso (a partir da pasta app_escrita):
    python run.py

O comando sobe um servidor local e abre o site, que é o próprio aplicativo.
Para encerrar, pressione Ctrl+C no terminal.
"""

import webbrowser

from app import config
from app.servidor import criar_servidor


def main() -> None:
    servidor = criar_servidor()
    url = f"http://{config.HOST}:{servidor.server_address[1]}/"

    print(f"{config.NOME_APP} rodando em {url}")
    print("Para encerrar, pressione Ctrl+C neste terminal.")
    webbrowser.open(url)

    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()
