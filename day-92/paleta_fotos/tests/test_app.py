import io

from PIL import Image

from app import create_app
from app.services import extrair_cores

NIVEIS = [0, 85, 170, 255]
CORES_40 = [(r, g, b) for r in NIVEIS for g in NIVEIS for b in NIVEIS][:40]


def criar_cliente(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "teste.sqlite"),
        "UPLOAD_FOLDER": str(tmp_path / "fotos"),
    })
    return app.test_client()


def imagem_png(cor):
    buffer = io.BytesIO()
    Image.new("RGB", (50, 50), cor).save(buffer, "PNG")
    buffer.seek(0)
    return buffer


def _saturada(hex_cor):
    r, g, b = (int(hex_cor[i:i + 2], 16) for i in (1, 3, 5))
    return max(r, g, b) - min(r, g, b) > 60


def test_extrai_cor_dominante(tmp_path):
    caminho = tmp_path / "vermelha.png"
    Image.new("RGB", (40, 40), (255, 0, 0)).save(caminho)
    assert extrair_cores(str(caminho)) == ["#ff0000"]


def test_cores_raras_aparecem(tmp_path):
    caminho = tmp_path / "amostra.png"
    imagem = Image.new("RGB", (100, 100), (255, 255, 255))
    imagem.paste((255, 0, 0), (0, 0, 10, 100))
    imagem.paste((0, 128, 0), (20, 0, 25, 100))
    imagem.save(caminho)
    assert extrair_cores(str(caminho)) == ["#ffffff", "#ff0000", "#008000"]


def test_tolerancia_controla_quantidade(tmp_path):
    caminho = tmp_path / "azuis.png"
    imagem = Image.new("RGB", (60, 60), (0, 120, 200))
    imagem.paste((20, 140, 230), (0, 0, 20, 60))
    imagem.paste((255, 0, 0), (50, 0, 60, 60))
    imagem.save(caminho)
    assert extrair_cores(str(caminho), tolerancia=30) == ["#0078c8", "#148ce6", "#ff0000"]
    assert extrair_cores(str(caminho), tolerancia=60) == ["#0078c8", "#ff0000"]


def test_extrai_todas_as_40_cores(tmp_path):
    caminho = tmp_path / "listras.png"
    imagem = Image.new("RGB", (200, 10))
    for i, cor in enumerate(CORES_40):
        imagem.paste(cor, (i * 5, 0, i * 5 + 5, 10))
    imagem.save(caminho)
    extraidas = extrair_cores(str(caminho))
    assert len(extraidas) == 40
    assert set(extraidas) == {"#%02x%02x%02x" % cor for cor in CORES_40}


def test_gradiente_colorido_nao_some(tmp_path):
    caminho = tmp_path / "gradiente.png"
    imagem = Image.new("RGB", (100, 100))
    for y in range(100):
        imagem.paste((255, 255 - y, 0), (0, y, 100, y + 1))
    imagem.save(caminho)
    cores = extrair_cores(str(caminho), tolerancia=30)
    assert len(cores) >= 3
    assert all(_saturada(cor) for cor in cores)


def test_transparencia_nao_vira_cor(tmp_path):
    caminho = tmp_path / "transparente.png"
    imagem = Image.new("RGBA", (50, 50), (255, 0, 0, 0))
    imagem.paste((0, 0, 255, 255), (0, 0, 50, 25))
    imagem.save(caminho)
    cores = extrair_cores(str(caminho))
    assert "#0000ff" in cores
    assert "#ff0000" not in cores


def test_extrai_e_marca_cores_salvas(tmp_path):
    cliente = criar_cliente(tmp_path)
    resposta = cliente.post("/api/extrair", data={"imagem": (imagem_png((0, 128, 255)), "foto.png")})
    dados = resposta.get_json()
    assert resposta.status_code == 200
    assert "#0080ff" in dados["cores"]
    assert dados["salvas"] == []

    cliente.post("/api/cores/salvar", json={"cores": ["#0080ff"]})
    dados = cliente.post("/api/extrair", data={"imagem": (imagem_png((0, 128, 255)), "foto.png")}).get_json()
    assert dados["salvas"] == ["#0080ff"]


def test_salva_cores_escolhidas_e_conjunto(tmp_path):
    cliente = criar_cliente(tmp_path)
    dados = cliente.post("/api/cores/salvar", json={"cores": ["#1abc9c", "#ff0000"]}).get_json()
    assert dados["novas"] == ["#1abc9c", "#ff0000"]

    dados = cliente.post("/api/cores/salvar", json={"cores": ["#ff0000"]}).get_json()
    assert dados["novas"] == [] and dados["ja_salvas"] == ["#ff0000"]
    assert cliente.get("/api/cores").get_json() == ["#1abc9c", "#ff0000"]

    primeira = cliente.post("/api/paletas/salvar", json={"cores": ["#1abc9c", "#ff0000"]}).get_json()
    assert primeira["nova"] is True
    assert primeira["paleta"]["cores"] == ["#1abc9c", "#ff0000"]
    segunda = cliente.post("/api/paletas/salvar", json={"cores": ["#1abc9c", "#ff0000"]}).get_json()
    assert segunda["nova"] is False


def test_salva_conjunto_com_40_cores(tmp_path):
    cliente = criar_cliente(tmp_path)
    cores = ["#%02x%02x%02x" % cor for cor in CORES_40]
    resposta = cliente.post("/api/paletas/salvar", json={"cores": cores})
    assert resposta.status_code == 200
    assert resposta.get_json()["paleta"]["cores"] == cores


def test_apaga_cores_salvas(tmp_path):
    cliente = criar_cliente(tmp_path)
    cliente.post("/api/cores/salvar", json={"cores": ["#1abc9c", "#ff0000", "#00ff00"]})
    dados = cliente.post("/api/cores/apagar", json={"cores": ["#ff0000", "#123456"]}).get_json()
    assert dados["apagadas"] == ["#ff0000"]
    assert cliente.get("/api/cores").get_json() == ["#1abc9c", "#00ff00"]


def test_apaga_conjuntos_salvos_e_protege_prontas(tmp_path):
    cliente = criar_cliente(tmp_path)
    salvo = cliente.post("/api/paletas/salvar", json={"cores": ["#1abc9c", "#ff0000"]}).get_json()["paleta"]
    prontas = [p["id"] for p in cliente.get("/api/paletas").get_json() if p["origem"] == "pronta"]
    dados = cliente.post("/api/paletas/apagar", json={"ids": [salvo["id"], prontas[0]]}).get_json()
    assert dados["apagadas"] == [salvo["id"]]
    ids = [p["id"] for p in cliente.get("/api/paletas").get_json()]
    assert salvo["id"] not in ids
    assert prontas[0] in ids


def test_tira_cor_do_conjunto(tmp_path):
    cliente = criar_cliente(tmp_path)
    paleta = cliente.post("/api/paletas/salvar", json={"cores": ["#1abc9c", "#ff0000", "#00ff00"]}).get_json()["paleta"]
    url = f"/api/paletas/{paleta['id']}/cores/apagar"
    dados = cliente.post(url, json={"cores": ["#ff0000"]}).get_json()
    assert dados["removida"] is False
    assert dados["paleta"]["cores"] == ["#1abc9c", "#00ff00"]
    dados = cliente.post(url, json={"cores": ["#1abc9c", "#00ff00"]}).get_json()
    assert dados["removida"] is True
    ids = [p["id"] for p in cliente.get("/api/paletas").get_json()]
    assert paleta["id"] not in ids


def test_tirar_cor_que_duplica_outro_conjunto_da_erro(tmp_path):
    cliente = criar_cliente(tmp_path)
    cliente.post("/api/paletas/salvar", json={"cores": ["#111111", "#222222"]})
    b = cliente.post("/api/paletas/salvar", json={"cores": ["#111111", "#222222", "#333333"]}).get_json()["paleta"]
    resposta = cliente.post(f"/api/paletas/{b['id']}/cores/apagar", json={"cores": ["#333333"]})
    assert resposta.status_code == 409


def test_nao_altera_conjunto_pronta(tmp_path):
    cliente = criar_cliente(tmp_path)
    pronta = next(p for p in cliente.get("/api/paletas").get_json() if p["origem"] == "pronta")
    resposta = cliente.post(f"/api/paletas/{pronta['id']}/cores/apagar", json={"cores": [pronta["cores"][0]]})
    assert resposta.status_code == 404


def test_rejeita_ids_invalidos(tmp_path):
    cliente = criar_cliente(tmp_path)
    assert cliente.post("/api/paletas/apagar", json={"ids": ["x"]}).status_code == 400


def test_pagina_mostra_paletas_e_botoes_de_apagar(tmp_path):
    cliente = criar_cliente(tmp_path)
    cliente.post("/api/paletas/salvar", json={"cores": ["#1abc9c", "#ff0000"]})
    html = cliente.get("/").get_data(as_text=True)
    assert "Paletas salvas" in html
    assert "Paletas prontas" in html
    assert "#ff0000" in html
    assert "Apagar conjuntos selecionados" in html


def test_rejeita_cor_invalida(tmp_path):
    cliente = criar_cliente(tmp_path)
    assert cliente.post("/api/cores/salvar", json={"cores": ["azul"]}).status_code == 400
