from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

READ_KEY = settings.mock_core_api_key
SYSTEM_KEY = settings.mock_core_system_key


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def test_health_is_public(client: TestClient) -> None:
    assert client.get("/core/health").status_code == 200


def test_read_key_can_read_balance(client: TestClient) -> None:
    response = client.get(
        "/core/accounts/acc-001/balance", headers={"X-Internal-API-Key": READ_KEY}
    )

    assert response.status_code == 200
    assert response.json()["availableKrw"] == 45_000_000


def test_read_without_key_is_rejected(client: TestClient) -> None:
    assert client.get("/core/accounts/acc-001/balance").status_code == 401


def test_system_key_is_not_a_read_key(client: TestClient) -> None:
    response = client.get("/core/accounts/acc-001", headers={"X-Internal-API-Key": SYSTEM_KEY})

    assert response.status_code == 401


def test_account_response_is_masked(client: TestClient) -> None:
    response = client.get("/core/accounts/acc-001", headers={"X-Internal-API-Key": READ_KEY})

    assert response.json()["accountNumberMasked"] == "110-***-456789"


def test_account_status_is_exposed_as_is_active(client: TestClient) -> None:
    response = client.get("/core/accounts/acc-010", headers={"X-Internal-API-Key": READ_KEY})

    assert response.json()["isActive"] is False
