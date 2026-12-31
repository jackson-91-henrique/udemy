"""Sobe o site Rex Automatizado em http://127.0.0.1:5000."""
from app import create_app

app = create_app()

if __name__ == "__main__":
    print("Rex Automatizado rodando em http://127.0.0.1:5000/jogar  (Ctrl+C para sair)")
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
