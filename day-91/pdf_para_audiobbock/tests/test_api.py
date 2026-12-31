import io

from app import database
from tests.helpers import build_pdf


def pdf_file(name: str = "livro.pdf"):
    return (io.BytesIO(build_pdf(["Texto de teste para a API."])), name)


def create(client, **form):
    data = {"file": pdf_file(), "voice_id": "gtts-pt-br", "speed": "1.0", "volume": "100"}
    data.update(form)
    return client.post("/api/v1/conversions", data=data, content_type="multipart/form-data")


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_voices_mark_premium_as_unavailable_without_key(client):
    voices = client.get("/api/v1/voices").get_json()["voices"]
    free = [voice for voice in voices if voice["provider"] == "gtts"]
    premium = [voice for voice in voices if voice["provider"] == "google"]
    assert free and all(voice["available"] for voice in free)
    assert premium and not any(voice["available"] for voice in premium)


def test_home_page_renders(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Converter em áudio" in response.get_data(as_text=True)


def test_create_conversion_returns_202_and_location(client):
    response = create(client, title="Meu livro", speed="1.25", volume="120")
    assert response.status_code == 202
    body = response.get_json()
    assert body["status"] == "queued"
    assert body["title"] == "Meu livro"
    assert body["speed"] == 1.25
    assert body["volume"] == 120
    assert response.headers["Location"].endswith(f"/api/v1/conversions/{body['id']}")


def test_rejects_file_that_is_not_pdf(client):
    response = client.post(
        "/api/v1/conversions",
        data={"file": (io.BytesIO(b"texto"), "nota.txt")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 415


def test_rejects_missing_file(client):
    response = client.post("/api/v1/conversions", data={}, content_type="multipart/form-data")
    assert response.status_code == 400


def test_rejects_speed_out_of_range(client):
    response = create(client, speed="9")
    assert response.status_code == 422
    assert "velocidade" in response.get_json()["error"].lower()


def test_rejects_unknown_voice(client):
    assert create(client, voice_id="voz-inexistente").status_code == 422


def test_unknown_conversion_returns_404(client):
    assert client.get("/api/v1/conversions/nao-existe").status_code == 404
    assert client.get("/api/v1/conversions/nao-existe/audio").status_code == 404


def test_audio_is_not_ready_while_queued(client):
    created = create(client).get_json()
    response = client.get(f"/api/v1/conversions/{created['id']}/audio")
    assert response.status_code == 409


def test_cannot_delete_while_queued(client):
    created = create(client).get_json()
    assert client.delete(f"/api/v1/conversions/{created['id']}").status_code == 409


def test_delete_completed_conversion(flask_app, client):
    created = create(client).get_json()
    database.update_record(
        flask_app.config["DATABASE_PATH"], created["id"],
        status="completed", stage="Concluído", progress=100,
    )
    assert client.delete(f"/api/v1/conversions/{created['id']}").status_code == 204
    assert client.get(f"/api/v1/conversions/{created['id']}").status_code == 404


def test_list_returns_created_items(client):
    create(client, title="Primeiro")
    create(client, title="Segundo")
    response = client.get("/api/v1/conversions").get_json()
    assert response["total"] == 2
    assert {item["title"] for item in response["items"]} == {"Primeiro", "Segundo"}


def test_unknown_api_route_returns_json(client):
    response = client.get("/api/v1/nao-existe")
    assert response.status_code == 404
    assert "error" in response.get_json()
