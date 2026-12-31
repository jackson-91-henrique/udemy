"""Ponto de entrada do Mostruário Moderno para DESENVOLVIMENTO.

Execute com:  python run.py

Para publicar o site, use o servidor de produção (Waitress). Veja docs/PRODUCAO.md.
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=app.config["APP_ENV"] != "producao")
