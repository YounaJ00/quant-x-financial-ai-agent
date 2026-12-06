import os

os.environ["AI_SERVER_API_KEY"] = "test-internal-key"
os.environ["KILL_SWITCH_ENABLED"] = "false"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health_is_public() -> None:
    response = client.get("/ai/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_api_docs_are_not_public() -> None:
    assert client.get("/openapi.json").status_code == 401
    assert client.get("/docs").status_code == 401


def test_request_without_key_is_rejected_before_routing() -> None:
    response = client.get("/ai/unknown")

    assert response.status_code == 401


def test_request_with_wrong_key_is_rejected() -> None:
    response = client.get("/ai/unknown", headers={"X-Internal-API-Key": "wrong"})

    assert response.status_code == 401


def test_request_with_valid_key_reaches_routing() -> None:
    response = client.get("/ai/unknown", headers={"X-Internal-API-Key": "test-internal-key"})

    assert response.status_code == 404
