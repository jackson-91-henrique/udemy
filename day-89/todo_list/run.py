"""Ponto de entrada do Todo List.

Para iniciar o site, execute na raiz do projeto:
    python run.py
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=app.debug)
