import os

import httpx2
import pytest

os.environ["AI_SERVER_API_KEY"] = "test-internal-key"
os.environ["KILL_SWITCH_ENABLED"] = "false"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)
KEY = {"X-Internal-API-Key": "test-internal-key", "X-User-Id": "analyst_001"}


def invoke(tool_name: str, agent_id: str, **extra_headers: str) -> httpx2.Response:
    headers = {**KEY, "X-Agent-Id": agent_id, **extra_headers}
    return client.post(f"/ai/tools/{tool_name}/invoke", json={"query": "삼성"}, headers=headers)


def test_status_codes_by_outcome() -> None:
    assert invoke("search_stock", "market-analyst-agent").status_code == 200
    assert invoke("search_stock", "research-agent").status_code == 403
    assert invoke("place_order", "manager-agent").status_code == 404


def test_invalid_params_return_422_without_input_values() -> None:
    headers = {**KEY, "X-Agent-Id": "market-analyst-agent"}

    response = client.post("/ai/tools/search_stock/invoke", json={"query": 900101}, headers=headers)

    assert response.status_code == 422
    assert response.json() == {"detail": "INVALID_PARAMS"}


def test_scope_header_from_caller_is_ignored() -> None:
    response = invoke("search_stock", "research-agent", **{"X-User-Scopes": "STOCK_MASTER_READ"})

    assert response.status_code == 403


def test_kill_switch_toggle_blocks_calls() -> None:
    client.post("/ai/kill-switch/activate", headers=KEY)
    try:
        assert invoke("search_stock", "market-analyst-agent").status_code == 503
    finally:
        client.post("/ai/kill-switch/deactivate", headers=KEY)

    assert invoke("search_stock", "market-analyst-agent").status_code == 200


@pytest.mark.parametrize("limit", [0, -1, 1001])
def test_recent_calls_limit_out_of_range_is_rejected(limit: int) -> None:
    response = client.get(f"/ai/tools/calls/recent?limit={limit}", headers=KEY)

    assert response.status_code == 422
