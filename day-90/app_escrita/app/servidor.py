"""Servidor HTTP local do App Escrita.

Usa só a biblioteca padrão (http.server). Um único endereço entrega:
  - o site (web/index.html);
  - os arquivos de static/ (CSS, JavaScript, imagens);
  - a API em /api/... (configurações, inspirações e rascunhos).

O servidor escuta só em 127.0.0.1, então apenas o seu computador acessa o app.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional
from urllib.parse import parse_qs, unquote, urlsplit

from api import rotas
from app import config

TIPOS_DE_ARQUIVO = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    # Navegadores só carregam módulos (import/export) com este tipo exato.
    # Sem ele, o Windows pode usar um tipo errado registrado no sistema.
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".ico": "image/x-icon",
    ".svg": "image/svg+xml",
    ".txt": "text/plain; charset=utf-8",
}


class CorpoInvalido(Exception):
    """Pedido recusado antes de chegar às rotas (corpo ausente, grande ou inválido)."""

    def __init__(self, status: int, mensagem: str) -> None:
        super().__init__(mensagem)
        self.status = status
        self.mensagem = mensagem


def arquivo_publico(caminho: str) -> Optional[Path]:
    """Devolve o arquivo do site para um caminho da URL, ou None se ele não deve ser servido."""
    if caminho in ("/", "/index.html"):
        return config.INDEX_HTML
    if caminho == "/favicon.ico":
        return config.FAVICON_ICO

    prefixo = "/static/"
    if not caminho.startswith(prefixo):
        return None
    try:
        alvo = (config.STATIC_DIR / caminho[len(prefixo):]).resolve()
    except (OSError, ValueError):
        return None
    # Nada sai de static/: nem "..", nem barras absolutas, nem links simbólicos
    if not alvo.is_relative_to(config.STATIC_DIR.resolve()) or not alvo.is_file():
        return None
    return alvo


class ManipuladorEscrita(BaseHTTPRequestHandler):
    """Recebe cada requisição e a entrega ao site, aos arquivos estáticos ou à API."""

    server_version = "AppEscrita/2.0"

    def do_GET(self) -> None:
        url = urlsplit(self.path)
        caminho = unquote(url.path)

        if caminho.startswith("/api/"):
            consulta = {chave: valores[0] for chave, valores in parse_qs(url.query).items()}
            status, dados = rotas.responder(
                "GET", caminho, consulta=consulta, pasta_rascunhos=self.server.pasta_rascunhos
            )
            self._enviar_json(status, dados)
            return

        arquivo = arquivo_publico(caminho)
        if arquivo is None:
            self._enviar(404, "text/plain; charset=utf-8", "Página não encontrada.".encode("utf-8"))
            return
        tipo = TIPOS_DE_ARQUIVO.get(arquivo.suffix.lower(), "application/octet-stream")
        self._enviar(200, tipo, arquivo.read_bytes())

    def do_POST(self) -> None:
        caminho = unquote(urlsplit(self.path).path)
        if not caminho.startswith("/api/"):
            self._enviar(404, "text/plain; charset=utf-8", "Página não encontrada.".encode("utf-8"))
            return

        try:
            corpo = self._ler_corpo_json()
        except CorpoInvalido as erro:
            self._enviar_json(erro.status, {"erro": erro.mensagem})
            return

        status, dados = rotas.responder(
            "POST", caminho, corpo=corpo, pasta_rascunhos=self.server.pasta_rascunhos
        )
        self._enviar_json(status, dados)

    def _ler_corpo_json(self) -> Any:
        try:
            tamanho = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise CorpoInvalido(400, "Cabeçalho Content-Length inválido.") from None
        if tamanho <= 0:
            raise CorpoInvalido(400, "A requisição precisa de um corpo em JSON.")
        if tamanho > config.LIMITE_CORPO_BYTES:
            raise CorpoInvalido(413, "Texto grande demais para uma única requisição.")

        bruto = self.rfile.read(tamanho)
        try:
            return json.loads(bruto.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise CorpoInvalido(400, "O corpo da requisição não é um JSON válido.") from None

    def _enviar_json(self, status: int, dados: dict[str, Any]) -> None:
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self._enviar(status, "application/json; charset=utf-8", corpo)

    def _enviar(self, status: int, tipo: str, corpo: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")  # edições aparecem ao recarregar a página
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        try:
            self.wfile.write(corpo)
        except ConnectionError:
            pass  # o navegador fechou a conexão antes de receber tudo

    def log_message(self, formato: str, *args: Any) -> None:
        pass  # mantém o terminal limpo; o endereço já aparece ao iniciar


class ServidorEscrita(ThreadingHTTPServer):
    """Servidor com uma thread por requisição, para o site e a API não travarem um ao outro."""

    daemon_threads = True
    # No Windows, reaproveitar a porta permitiria "roubar" a porta de outro programa
    allow_reuse_address = False

    def __init__(self, endereco: tuple[str, int], pasta_rascunhos: Optional[Path] = None) -> None:
        super().__init__(endereco, ManipuladorEscrita)
        self.pasta_rascunhos = Path(pasta_rascunhos) if pasta_rascunhos else config.RASCUNHOS_DIR


def criar_servidor(
    porta: int = config.PORTA,
    pasta_rascunhos: Optional[Path] = None,
) -> ServidorEscrita:
    """Cria o servidor. Se a porta estiver ocupada, o sistema escolhe uma porta livre."""
    try:
        return ServidorEscrita((config.HOST, porta), pasta_rascunhos)
    except OSError:
        return ServidorEscrita((config.HOST, 0), pasta_rascunhos)
