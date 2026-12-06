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
SYSTEM_HEADERS = {"X-System-Key": settings.mock_core_system_key}


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def submit_pending_order(
    client: TestClient, account_id: str = "acc-003", quantity: int = 10
) -> str:
    response = client.post(
        "/core/orders",
        json={
            "accountId": account_id,
            "ticker": "005930",
            "side": "BUY",
            "quantity": quantity,
            "price": 70_000,
            "submittedBy": "senior_001",
        },
        headers={**SYSTEM_HEADERS, "X-Idempotency-Key": str(uuid.uuid4())},
    )
    order_id: str = response.json()["orderId"]
    return order_id


def approve(client: TestClient, order_id: str) -> httpx2.Response:
    return client.post(
        f"/core/orders/{order_id}/approve", json={"decidedBy": "senior_001"}, headers=SYSTEM_HEADERS
    )


def read_available_krw(client: TestClient, account_id: str) -> int:
    response = client.get(
        f"/core/accounts/{account_id}/balance", headers={"X-Internal-API-Key": READ_KEY}
    )
    available_krw: int = response.json()["availableKrw"]
    return available_krw


def test_read_only_key_cannot_approve(client: TestClient) -> None:
    order_id = submit_pending_order(client)

    response = client.post(
        f"/core/orders/{order_id}/approve",
        json={"decidedBy": "senior_001"},
        headers={"X-Internal-API-Key": READ_KEY},
    )

    assert response.status_code == 403


def test_approval_executes_order_and_reduces_available_amount(client: TestClient) -> None:
    order_id = submit_pending_order(client, "acc-002")
    available_before = read_available_krw(client, "acc-002")

    response = approve(client, order_id)

    assert response.status_code == 200
    assert response.json()["status"] == "EXECUTED"
    assert response.json()["executedAt"] is not None
    assert read_available_krw(client, "acc-002") == available_before - 700_000


def test_approved_order_cannot_be_approved_again(client: TestClient) -> None:
    order_id = submit_pending_order(client)
    approve(client, order_id)

    response = approve(client, order_id)

    assert response.status_code == 409
    assert response.json()["detail"] == {
        "error": "INVALID_TRANSITION",
        "fromStatus": "EXECUTED",
        "toStatus": "EXECUTED",
    }


def test_rejected_order_cannot_be_approved(client: TestClient) -> None:
    order_id = submit_pending_order(client)
    rejection = client.post(
        f"/core/orders/{order_id}/reject",
        json={"decidedBy": "senior_001", "reason": "근거 부족"},
        headers=SYSTEM_HEADERS,
    )

    response = approve(client, order_id)

    assert rejection.json()["status"] == "REJECTED"
    assert rejection.json()["rejectReason"] == "근거 부족"
    assert response.status_code == 409


def test_rejection_requires_reason(client: TestClient) -> None:
    order_id = submit_pending_order(client)

    response = client.post(
        f"/core/orders/{order_id}/reject",
        json={"decidedBy": "senior_001", "reason": ""},
        headers=SYSTEM_HEADERS,
    )

    assert response.status_code == 422


def test_overdue_order_expires_instead_of_executing(client: TestClient) -> None:
    order_id = submit_pending_order(client)
    with closing(connect()) as connection, connection:
        connection.execute(
            "UPDATE mock_orders SET decision_required_by = ? WHERE order_id = ?",
            ("2000-01-01T00:00:00+00:00", order_id),
        )

    response = approve(client, order_id)

    assert response.status_code == 409
    assert response.json()["detail"]["fromStatus"] == "EXPIRED"
    with closing(connect()) as connection:
        stored = connection.execute(
            "SELECT status FROM mock_orders WHERE order_id = ?", (order_id,)
        ).fetchone()
    assert stored["status"] == "EXPIRED"


def read_stored_status(order_id: str) -> str:
    with closing(connect()) as connection:
        stored = connection.execute(
            "SELECT status FROM mock_orders WHERE order_id = ?", (order_id,)
        ).fetchone()
    status: str = stored["status"]
    return status


def test_approval_rechecks_balance_spent_by_earlier_execution(client: TestClient) -> None:
    # acc-006의 주문 가능 금액은 1,200만 원이다. 700만 원짜리 두 건은 각각 접수를 통과한다.
    first_order_id = submit_pending_order(client, "acc-006", quantity=100)
    second_order_id = submit_pending_order(client, "acc-006", quantity=100)
    approve(client, first_order_id)

    response = approve(client, second_order_id)

    assert response.status_code == 409
    assert response.json()["detail"]["error"] == "INSUFFICIENT_BALANCE"
    assert read_stored_status(second_order_id) == "PENDING"
    assert read_available_krw(client, "acc-006") == 5_000_000


def test_order_on_account_closed_after_submission_is_not_executed(client: TestClient) -> None:
    order_id = submit_pending_order(client, "acc-007")
    with closing(connect()) as connection, connection:
        connection.execute("UPDATE mock_accounts SET active = 0 WHERE account_id = 'acc-007'")

    response = approve(client, order_id)

    assert response.status_code == 409
    assert response.json()["detail"]["error"] == "ACCOUNT_INACTIVE"
    assert read_stored_status(order_id) == "PENDING"


def test_unknown_order_is_not_found(client: TestClient) -> None:
    assert approve(client, "ord-unknown").status_code == 404
