"""Testes das fotos (Wikimedia Commons, foto própria e ilustração de reserva). Sem internet."""
import requests

from app.alimentos_naturais import alimento_por_slug
from app.fotos import FotoService, arquivo_foto_local, escolher_foto, ilustracao_svg
from tests.dados_usda import BANANA_USDA_DETALHE


class RespostaFalsa:
    def __init__(self, dados):
        self._dados = dados
        self.status_code = 200

    def json(self):
        return self._dados


class SessaoFalsa:
    def __init__(self, resposta=None, excecao=None):
        self.resposta = resposta
        self.excecao = excecao
        self.chamadas = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.chamadas.append({"url": url, "params": params})
        if self.excecao is not None:
            raise self.excecao
        return self.resposta


RESPOSTA_COMMONS = {
    "batchcomplete": True,
    "query": {
        "pages": [
            {
                "index": 2,
                "title": "File:Desenho.svg",
                "imageinfo": [{"mime": "image/svg+xml", "thumburl": "https://upload.exemplo/desenho.png"}],
            },
            {
                "index": 1,
                "title": "File:Banana.jpg",
                "imageinfo": [{
                    "mime": "image/jpeg",
                    "thumburl": "https://upload.exemplo/banana-640.jpg",
                    "descriptionurl": "https://commons.exemplo/File:Banana.jpg",
                    "extmetadata": {
                        "Artist": {"value": '<a href="https://perfil.exemplo">Maria Silva</a>'},
                        "LicenseShortName": {"value": "CC BY-SA 4.0"},
                    },
                }],
            },
        ]
    },
}


def test_escolhe_a_primeira_imagem_aceita_e_limpa_os_creditos():
    foto = escolher_foto(RESPOSTA_COMMONS)

    assert foto["url"] == "https://upload.exemplo/banana-640.jpg"
    assert foto["autor"] == "Maria Silva"
    assert foto["licenca"] == "CC BY-SA 4.0"
    assert foto["pagina"] == "https://commons.exemplo/File:Banana.jpg"


def test_sem_imagem_aceitavel_devolve_none():
    assert escolher_foto({"batchcomplete": True}) is None
    assert escolher_foto({"query": {"pages": [{"index": 1, "imageinfo": [{"mime": "image/gif"}]}]}}) is None


def test_busca_na_commons_com_o_termo_e_guarda_o_resultado():
    sessao = SessaoFalsa(RespostaFalsa(RESPOSTA_COMMONS))
    servico = FotoService(cache_segundos=0, session=sessao)

    foto = servico.buscar_foto("banana fruit")

    chamada = sessao.chamadas[0]
    assert chamada["url"] == "https://commons.wikimedia.org/w/api.php"
    assert chamada["params"]["gsrsearch"] == "banana fruit"
    assert chamada["params"]["gsrnamespace"] == 6
    assert foto["autor"] == "Maria Silva"


def test_falha_da_commons_pausa_novas_tentativas():
    sessao = SessaoFalsa(excecao=requests.ConnectionError())
    servico = FotoService(cache_segundos=0, session=sessao)

    assert servico.buscar_foto("banana fruit") is None
    assert servico.buscar_foto("apple fruit") is None
    assert len(sessao.chamadas) == 1  # a segunda chamada nem saiu: está em pausa


def test_termo_vazio_nao_consulta_a_commons():
    sessao = SessaoFalsa(RespostaFalsa({}))
    assert FotoService(cache_segundos=0, session=sessao).buscar_foto("") is None
    assert sessao.chamadas == []


def test_ilustracao_escapa_o_nome():
    svg = ilustracao_svg('Caju <"teste">', "🍎")

    assert svg.startswith("<svg")
    assert "&lt;" in svg
    assert "&quot;" in svg
    assert "<\"teste\">" not in svg


def test_sem_foto_propria_retorna_none():
    assert arquivo_foto_local("nao-existe-mesmo") is None


def test_rota_da_foto_sem_imagem_devolve_ilustracao(client, fotos):
    resposta = client.get("/foto/banana")

    assert resposta.status_code == 200
    assert resposta.mimetype == "image/svg+xml"
    assert "🍌" in resposta.get_data(as_text=True)


def test_rota_da_foto_redireciona_para_a_imagem_encontrada(client, fotos):
    fotos.resultado = {"url": "https://upload.exemplo/banana.jpg", "pagina": "", "autor": "", "licenca": ""}
    resposta = client.get("/foto/banana")

    assert resposta.status_code == 302
    assert resposta.headers["Location"] == "https://upload.exemplo/banana.jpg"
    assert fotos.buscas == ["banana fruit"]


def test_rota_da_foto_de_alimento_desconhecido_da_404(client):
    assert client.get("/foto/nao-existe").status_code == 404


def test_pagina_de_frutas_mostra_as_fotos_e_a_busca(client):
    corpo = client.get("/frutas").get_data(as_text=True)

    assert "/foto/banana" in corpo
    assert "data-filtro-lista" in corpo
    assert 'action="/buscar"' in corpo


def test_alimento_in_natura_com_credito_da_foto(client, fotos):
    fotos.resultado = {
        "url": "https://upload.exemplo/banana.jpg",
        "pagina": "https://commons.exemplo/File:Banana.jpg",
        "autor": "Maria Silva",
        "licenca": "CC BY-SA 4.0",
    }
    corpo = client.get(f"/natural/{BANANA_USDA_DETALHE['fdcId']}?grupo=banana").get_data(as_text=True)

    assert "/foto/banana" in corpo
    assert "Maria Silva" in corpo
    assert "CC BY-SA 4.0" in corpo


def test_alimento_in_natura_sem_grupo_usa_imagem_padrao(client, fotos):
    corpo = client.get(f"/natural/{BANANA_USDA_DETALHE['fdcId']}").get_data(as_text=True)

    assert "sem-imagem.svg" in corpo
    assert "Wikimedia Commons" not in corpo


def test_slug_do_alimento_encontra_o_item_da_lista():
    assert alimento_por_slug("banana")["nome"] == "Banana"
    assert alimento_por_slug("") is None
