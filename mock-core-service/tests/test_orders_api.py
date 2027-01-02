import uuid
from collections.abc import Iterator
from contextlib import closing

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db import connect
from app.main import app

READ_KEY = settings.mock_core_api_key
SYSTEM_KEY = settings.mock_core_system_key


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def order_body(
    account_id: str = "acc-001",
    quantity: int = 10,
    price: int = 70_000,
    submitted_by: str = "senior_001",
) -> dict[str, str | int]:
    return {
        "accountId": account_id,
        "ticker": "005930",
        "side": "BUY",
        "quantity": quantity,
        "price": price,
        "submittedBy": submitted_by,
    }


def submit_order(
    client: TestClient,
    body: dict[str, str | int],
    *,
    idempotency_key: str | None = None,
    headers: dict[str, str] | None = None,
) -> httpx2.Response:
    request_headers = {"X-Idempotency-Key": idempotency_key or str(uuid.uuid4())}
    request_headers.update(headers if headers is not None else {"X-System-Key": SYSTEM_KEY})
    return client.post("/core/orders", json=body, headers=request_headers)


def test_read_only_key_cannot_submit_order(client: TestClient) -> None:
    response = submit_order(client, order_body(), headers={"X-Internal-API-Key": READ_KEY})

    assert response.status_code == 403


def test_order_without_key_is_rejected(client: TestClient) -> None:
    response = submit_order(client, order_body(), headers={})

    assert response.status_code == 401


def test_system_key_submits_pending_order(client: TestClient) -> None:
    response = submit_order(client, order_body())

    assert response.status_code == 201
    assert response.json()["status"] == "PENDING"
    assert response.json()["estimatedAmountKrw"] == 700_000


def test_same_idempotency_key_returns_existing_order(client: TestClient) -> None:
    idempotency_key = str(uuid.uuid4())
    first = submit_order(client, order_body(), idempotency_key=idempotency_key)

    second = submit_order(client, order_body(), idempotency_key=idempotency_key)

    assert second.status_code == 200
    assert second.json()["isDuplicate"] is True
    assert second.json()["orderId"] == first.json()["orderId"]


def test_same_idempotency_key_with_different_order_is_rejected(client: TestClient) -> None:
    idempotency_key = str(uuid.uuid4())
    first = submit_order(client, order_body(), idempotency_key=idempotency_key)

    second = submit_order(client, order_body(quantity=20), idempotency_key=idempotency_key)

    assert second.status_code == 409
    assert second.json()["detail"] == {
        "error": "IDEMPOTENCY_KEY_REUSED",
        "orderId": first.json()["orderId"],
    }


def test_order_over_single_limit_is_rejected(client: TestClient) -> None:
    response = submit_order(client, order_body("acc-005", quantity=2_000, price=60_000))

    assert response.status_code == 409
    assert response.json()["detail"]["error"] == "SINGLE_LIMIT_EXCEEDED"


def test_orders_over_daily_limit_are_rejected(client: TestClient) -> None:
    body = order_body("acc-005", quantity=1_000, price=90_000, submitted_by="daily-limit-user")
    for _ in range(5):
        assert submit_order(client, body).status_code == 201

    response = submit_order(client, body)

    assert response.status_code == 409
    assert response.json()["detail"]["alreadyUsed"] == 450_000_000


def test_overdue_pending_orders_do_not_count_toward_daily_limit(client: TestClient) -> None:
    body = order_body("acc-005", quantity=1_000, price=90_000, submitted_by="overdue-limit-user")
    for _ in range(5):
        assert submit_order(client, body).status_code == 201
    with closing(connect()) as connection, connection:
        connection.execute(
            "UPDATE mock_orders SET decision_required_by = ? WHERE submitted_by = ?",
            ("2000-01-01T00:00:00+00:00", "overdue-limit-user"),
        )

    response = submit_order(client, body)

    assert response.status_code == 201


def test_order_over_available_balance_is_rejected(client: TestClient) -> None:
    response = submit_order(client, order_body("acc-009", quantity=100, price=80_000))

    assert response.status_code == 409
    assert response.json()["detail"]["error"] == "INSUFFICIENT_BALANCE"


def test_order_on_closed_account_is_rejected(client: TestClient) -> None:
    response = submit_order(client, order_body("acc-010", quantity=1, price=1_000))

    assert response.status_code == 409
    assert response.json()["detail"]["error"] == "ACCOUNT_INACTIVE"


def test_limit_is_checked_before_balance(client: TestClient) -> None:
    response = submit_order(client, order_body("acc-009", quantity=2_000, price=60_000))

    assert response.json()["detail"]["error"] == "SINGLE_LIMIT_EXCEEDED"


def test_order_without_idempotency_key_is_rejected(client: TestClient) -> None:
    response = client.post("/core/orders", json=order_body(), headers={"X-System-Key": SYSTEM_KEY})

    assert response.status_code == 422


def read_order(client: TestClient, order_id: str, headers: dict[str, str]) -> httpx2.Response:
    return client.get(f"/core/orders/{order_id}", headers=headers)


def test_system_key_reads_submitted_order(client: TestClient) -> None:
    order_id = submit_order(client, order_body()).json()["orderId"]

    response = read_order(client, order_id, {"X-System-Key": SYSTEM_KEY})

    assert response.status_code == 200
    assert response.json()["orderId"] == order_id
    assert response.json()["status"] == "PENDING"


def test_read_only_key_cannot_read_order(client: TestClient) -> None:
    order_id = submit_order(client, order_body()).json()["orderId"]

    response = read_order(client, order_id, {"X-Internal-API-Key": READ_KEY})

    assert response.status_code == 403


def test_reading_overdue_order_shows_expired(client: TestClient) -> None:
    order_id = submit_order(client, order_body()).json()["orderId"]
    with closing(connect()) as connection, connection:
        connection.execute(
            "UPDATE mock_orders SET decision_required_by = ? WHERE order_id = ?",
            ("2000-01-01T00:00:00+00:00", order_id),
        )

    response = read_order(client, order_id, {"X-System-Key": SYSTEM_KEY})

    assert response.json()["status"] == "EXPIRED"


def test_reading_unknown_order_is_not_found(client: TestClient) -> None:
    response = read_order(client, "ord-unknown", {"X-System-Key": SYSTEM_KEY})

    assert response.status_code == 404
