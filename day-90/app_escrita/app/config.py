"""Configurações centrais do App Escrita.

Todos os caminhos são calculados a partir da pasta raiz do projeto,
então o app funciona mesmo que o comando seja executado de outra pasta.

As regras de tempo ficam aqui e chegam ao site pela rota /api/config,
para que o navegador nunca tenha uma cópia separada dos números.
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

NOME_APP = "App Escrita"

# Servidor local: o site e a API usam sempre este endereço e esta porta
HOST = "127.0.0.1"
PORTA = 8000
LIMITE_CORPO_BYTES = 2 * 1024 * 1024  # tamanho máximo de uma requisição

# Regras do desafio (em milissegundos)
LIMITE_INATIVIDADE_MS = 5000   # tempo sem digitar até o texto ser apagado
JANELA_AVISO_MS = 2000         # últimos instantes em que o alerta vermelho aparece
INTERVALO_ATUALIZACAO_MS = 50
DURACAO_PISCADA_MS = 90
QUANTIDADE_PISCADAS = 3

# Meta de palavras: ao atingi-la, o texto fica seguro na tela
META_PALAVRAS_PADRAO = 200
META_PALAVRAS_MINIMA = 10
META_PALAVRAS_MAXIMA = 5000

# Caminhos
WEB_DIR = BASE_DIR / "web"
INDEX_HTML = WEB_DIR / "index.html"
STATIC_DIR = BASE_DIR / "static"
FAVICON_ICO = STATIC_DIR / "favicon" / "favicon.ico"
TEMPLATES_DIR = BASE_DIR / "templates"
INSPIRACOES_JSON = TEMPLATES_DIR / "inspiracoes.json"
INSTANCE_DIR = BASE_DIR / "instance"
RASCUNHOS_DIR = INSTANCE_DIR / "rascunhos"
