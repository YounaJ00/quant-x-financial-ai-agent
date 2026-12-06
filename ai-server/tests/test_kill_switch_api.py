import os

os.environ["AI_SERVER_API_KEY"] = "test-internal-key"
os.environ["KILL_SWITCH_ENABLED"] = "false"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)
KEY = {"X-Internal-API-Key": "test-internal-key"}


def test_kill_switch_can_be_toggled_at_runtime() -> None:
    try:
        assert client.post("/ai/kill-switch/activate", headers=KEY).json() == {"active": True}
        assert client.get("/ai/kill-switch", headers=KEY).json() == {"active": True}
    finally:
        client.post("/ai/kill-switch/deactivate", headers=KEY)

    assert client.get("/ai/kill-switch", headers=KEY).json() == {"active": False}


def test_kill_switch_requires_internal_key() -> None:
    assert client.post("/ai/kill-switch/activate").status_code == 401
