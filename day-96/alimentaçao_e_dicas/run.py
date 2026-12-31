"""Inicia o servidor de desenvolvimento.

Com o venv ativado, rode:  python run.py
Depois acesse no navegador:  http://127.0.0.1:5000
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
