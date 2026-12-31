"""Testes do servidor HTTP: site, arquivos estáticos e API na mesma porta."""

import http.client
import json
import threading
import urllib.error
import urllib.request

import pytest

from app import config
from app.servidor import criar_servidor

# Sem proxy: os testes falam só com o próprio computador
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def requisitar(url, metodo="GET", corpo=None, cabecalhos=None):
    dados = None
    if corpo is not None:
        dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode("utf-8")
    pedido = urllib.request.Request(url, data=dados, method=metodo, headers=cabecalhos or {})
    try:
        with OPENER.open(pedido, timeout=5) as resposta:
            return resposta.status, resposta.headers, resposta.read()
    except urllib.error.HTTPError as erro:
        return erro.code, erro.headers, erro.read()


@pytest.fixture
def servidor(tmp_path):
    srv = criar_servidor(porta=0, pasta_rascunhos=tmp_path)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield srv
    srv.shutdown()
    srv.server_close()


@pytest.fixture
def base(servidor):
    host, porta = servidor.server_address[:2]
    return f"http://{host}:{porta}"


def test_pagina_inicial_entrega_o_site(base):
    status, cabecalhos, corpo = requisitar(base + "/")

    assert status == 200
    assert cabecalhos["Content-Type"].startswith("text/html")
    assert "App Escrita".encode("utf-8") in corpo


def test_index_html_tambem_abre_o_site(base):
    status, _, _ = requisitar(base + "/index.html")

    assert status == 200


@pytest.mark.parametrize("caminho", ["/static/js/site.js", "/static/js/motor.js"])
def test_modulos_javascript_chegam_com_tipo_correto(base, caminho):
    status, cabecalhos, _ = requisitar(base + caminho)

    assert status == 200
    assert cabecalhos["Content-Type"].startswith("text/javascript")


def test_css_e_favicon_sao_servidos(base):
    status_css, cabecalhos, _ = requisitar(base + "/static/css/estilo.css")
    status_ico, _, _ = requisitar(base + "/favicon.ico")

    assert status_css == 200
    assert cabecalhos["Content-Type"].startswith("text/css")
    assert status_ico == 200


@pytest.mark.parametrize("caminho", ["/static/../run.py", "/%2e%2e/run.py", "/app/config.py"])
def test_arquivos_fora_do_site_nao_sao_servidos(base, caminho):
    status, _, corpo = requisitar(base + caminho)

    assert status == 404
    assert b"BASE_DIR" not in corpo


def test_rota_inexistente_devolve_404(base):
    status, _, _ = requisitar(base + "/nao-existe")

    assert status == 404


def test_api_config_responde_em_json(base):
    status, cabecalhos, corpo = requisitar(base + "/api/config")
    dados = json.loads(corpo)

    assert status == 200
    assert cabecalhos["Content-Type"].startswith("application/json")
    assert dados["limiteInatividadeMs"] == 5000
    assert dados["metaPadrao"] == config.META_PALAVRAS_PADRAO


def test_api_inspiracao_devolve_uma_frase(base):
    status, _, corpo = requisitar(base + "/api/inspiracao")

    assert status == 200
    assert json.loads(corpo)["frase"]


def test_post_rascunho_grava_arquivo_na_pasta(base, tmp_path):
    status, _, corpo = requisitar(
        base + "/api/rascunhos",
        metodo="POST",
        corpo={"texto": "Rascunho de teste"},
        cabecalhos={"Content-Type": "application/json"},
    )
    arquivo = tmp_path / json.loads(corpo)["arquivo"]

    assert status == 201
    assert arquivo.read_text(encoding="utf-8") == "Rascunho de teste"


def test_post_com_json_invalido_devolve_400(base, tmp_path):
    status, _, corpo = requisitar(
        base + "/api/rascunhos",
        metodo="POST",
        corpo=b"{isto nao e json",
        cabecalhos={"Content-Type": "application/json"},
    )

    assert status == 400
    assert "erro" in json.loads(corpo)
    assert list(tmp_path.iterdir()) == []


def test_post_sem_corpo_devolve_400(base):
    status, _, _ = requisitar(base + "/api/rascunhos", metodo="POST")

    assert status == 400


def test_corpo_maior_que_o_limite_e_recusado_antes_de_ser_lido(servidor):
    host, porta = servidor.server_address[:2]
    conexao = http.client.HTTPConnection(host, porta, timeout=5)
    conexao.putrequest("POST", "/api/rascunhos")
    conexao.putheader("Content-Type", "application/json")
    conexao.putheader("Content-Length", str(config.LIMITE_CORPO_BYTES + 1))
    conexao.endheaders()

    resposta = conexao.getresponse()
    assert resposta.status == 413
    conexao.close()
