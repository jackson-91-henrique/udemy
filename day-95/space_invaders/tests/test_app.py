"""Testes da página, dos arquivos estáticos e da API."""


def test_home_page_loads_and_points_to_api(client):
    response = client.get("/")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "<title>Space Invaders</title>" in html
    assert 'data-scores-url="/api/scores"' in html


def test_static_assets_are_served(client):
    for path in ("/static/css/style.css", "/static/js/game.js", "/static/favicon/favicon.svg"):
        assert client.get(path).status_code == 200, path


def test_health_endpoint(client):
    assert client.get("/api/health").get_json() == {"status": "ok"}


def test_scores_are_saved_and_sorted(client):
    client.post("/api/scores", json={"player": "Ana", "score": 120})
    client.post("/api/scores", json={"player": "Bia", "score": 300})

    rows = client.get("/api/scores").get_json()

    assert [r["player"] for r in rows] == ["Bia", "Ana"]
    assert rows[0]["score"] == 300


def test_missing_name_becomes_anonymous(client):
    response = client.post("/api/scores", json={"score": 10})
    assert response.status_code == 201
    assert response.get_json()["player"] == "Anônimo"


def test_invalid_score_is_rejected(client):
    assert client.post("/api/scores", json={"player": "X", "score": "abc"}).status_code == 400
    assert client.post("/api/scores", json={"player": "X", "score": -1}).status_code == 400


def test_invalid_json_is_rejected(client):
    response = client.post("/api/scores", data="não é json", content_type="text/plain")
    assert response.status_code == 400
