import sqlite3
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status

from app.accounts import find_account
from app.config import settings
from app.order_status import OrderStatus
from app.schemas import OrderCreateRequest, OrderResponse


class OrderConflictError(Exception):
    def __init__(self, code: str, details: dict[str, int | str]) -> None:
        super().__init__(code)
        self.code = code
        self.details = details


def create_order(
    connection: sqlite3.Connection, request: OrderCreateRequest, idempotency_key: str
) -> OrderResponse:
    """주문을 PENDING으로 접수한다.

    검사 순서는 멱등성, 계좌 상태, 단일 한도, 일일 누적 한도, 잔고다. 순서를 고정해야
    여러 조건에 동시에 걸리는 주문도 매번 같은 사유로 거절돼 감사에서 설명할 수 있다.
    """
    # 시한이 지난 대기 주문이 일일 누적 한도를 계속 차지하지 않게 접수 전에도 만료를 반영한다.
    expire_overdue_orders(connection)
    # 일일 누적 합계를 읽고 쓰는 사이에 다른 접수가 끼어들지 못하게 쓰기 잠금부터 잡는다.
    connection.execute("BEGIN IMMEDIATE")
    with connection:
        existing_order = find_order_by_idempotency_key(connection, idempotency_key)
        if existing_order is not None:
            validate_same_order_request(existing_order, request)
            return to_order_response(existing_order, is_duplicate=True)

        order_amount = request.quantity * request.price
        validate_order_acceptance(connection, request, order_amount)
        order_id = insert_pending_order(connection, request, idempotency_key, order_amount)
    return to_order_response(find_order(connection, order_id))


def validate_same_order_request(existing_order: sqlite3.Row, request: OrderCreateRequest) -> None:
    # 같은 키는 같은 요청의 재전송이어야 한다. 내용이 다르면 키를 잘못 재사용한 것이라
    # 예전 주문을 돌려주면 호출한 쪽은 새 주문이 접수된 줄 알게 된다.
    is_same_request = (
        existing_order["account_id"] == request.account_id
        and existing_order["ticker"] == request.ticker
        and existing_order["side"] == request.side
        and existing_order["quantity"] == request.quantity
        and existing_order["price"] == request.price
        and existing_order["submitted_by"] == request.submitted_by
        and existing_order["research_report_id"] == request.research_report_id
    )
    if not is_same_request:
        raise OrderConflictError("IDEMPOTENCY_KEY_REUSED", {"orderId": existing_order["order_id"]})


def validate_order_acceptance(
    connection: sqlite3.Connection, request: OrderCreateRequest, order_amount: int
) -> None:
    account = find_account(connection, request.account_id)
    if not account["active"]:
        raise OrderConflictError("ACCOUNT_INACTIVE", {"accountId": request.account_id})

    if order_amount > settings.order_single_limit_krw:
        raise OrderConflictError(
            "SINGLE_LIMIT_EXCEEDED",
            {"limit": settings.order_single_limit_krw, "requested": order_amount},
        )

    used_today = sum_today_order_amount(connection, request.account_id, request.submitted_by)
    if used_today + order_amount > settings.order_daily_limit_krw:
        raise OrderConflictError(
            "DAILY_LIMIT_EXCEEDED",
            {
                "limit": settings.order_daily_limit_krw,
                "alreadyUsed": used_today,
                "requested": order_amount,
            },
        )

    # 매도는 보유 수량을 봐야 하는데 가상 원장에는 보유 종목이 없어 매수만 검사한다.
    if request.side == "BUY" and account["available_krw"] < order_amount:
        raise OrderConflictError(
            "INSUFFICIENT_BALANCE",
            {"available": account["available_krw"], "requested": order_amount},
        )


def sum_today_order_amount(
    connection: sqlite3.Connection, account_id: str, submitted_by: str
) -> int:
    # 계좌와 요청자를 함께 본다. 계좌를 바꿔 가며 쪼개는 주문까지는 막지 않는다.
    today = datetime.now(UTC).date().isoformat()
    used_today: int = connection.execute(
        """
        SELECT COALESCE(SUM(estimated_amount_krw), 0) FROM mock_orders
         WHERE account_id = ? AND submitted_by = ?
           AND substr(created_at, 1, 10) = ?
           AND status IN (?, ?)
        """,
        (account_id, submitted_by, today, OrderStatus.PENDING, OrderStatus.EXECUTED),
    ).fetchone()[0]
    return used_today


def insert_pending_order(
    connection: sqlite3.Connection,
    request: OrderCreateRequest,
    idempotency_key: str,
    order_amount: int,
) -> str:
    order_id = f"ord-{uuid.uuid4()}"
    created_at = datetime.now(UTC)
    decision_required_by = created_at + timedelta(seconds=settings.order_decision_timeout_sec)
    connection.execute(
        """
        INSERT INTO mock_orders
            (order_id, idempotency_key, account_id, ticker, side, quantity, price,
             estimated_amount_krw, status, submitted_by, research_report_id,
             created_at, decision_required_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            order_id,
            idempotency_key,
            request.account_id,
            request.ticker,
            request.side,
            request.quantity,
            request.price,
            order_amount,
            OrderStatus.PENDING,
            request.submitted_by,
            request.research_report_id,
            created_at.isoformat(),
            decision_required_by.isoformat(),
        ),
    )
    return order_id


def read_order(connection: sqlite3.Connection, order_id: str) -> OrderResponse:
    # 대사는 이 응답을 정답으로 삼아 사내 기록을 고친다. 시한이 지난 주문을 PENDING으로
    # 돌려주면 대사가 만료를 놓치므로 읽기 전에도 만료를 반영한다.
    expire_overdue_orders(connection)
    return to_order_response(find_order(connection, order_id))


def find_order_by_idempotency_key(
    connection: sqlite3.Connection, idempotency_key: str
) -> sqlite3.Row | None:
    order: sqlite3.Row | None = connection.execute(
        "SELECT * FROM mock_orders WHERE idempotency_key = ?", (idempotency_key,)
    ).fetchone()
    return order


def find_order(connection: sqlite3.Connection, order_id: str) -> sqlite3.Row:
    order: sqlite3.Row | None = connection.execute(
        "SELECT * FROM mock_orders WHERE order_id = ?", (order_id,)
    ).fetchone()
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"order not found: {order_id}")
    return order


def to_order_response(order: sqlite3.Row, *, is_duplicate: bool = False) -> OrderResponse:
    return OrderResponse(
        order_id=order["order_id"],
        account_id=order["account_id"],
        ticker=order["ticker"],
        side=order["side"],
        quantity=order["quantity"],
        price=order["price"],
        estimated_amount_krw=order["estimated_amount_krw"],
        status=order["status"],
        submitted_by=order["submitted_by"],
        research_report_id=order["research_report_id"],
        decided_by=order["decided_by"],
        decided_at=order["decided_at"],
        executed_at=order["executed_at"],
        execution_price_krw=order["execution_price_krw"],
        actual_amount_krw=order["actual_amount_krw"],
        reject_reason=order["reject_reason"],
        created_at=order["created_at"],
        decision_required_by=order["decision_required_by"],
        is_duplicate=is_duplicate,
    )


def expire_overdue_orders(connection: sqlite3.Connection) -> None:
    """결재 시한을 넘긴 대기 주문을 만료시킨다.

    스케줄러 대신 접수·결재 직전에 돌린다. 서비스가 꺼져 있던 동안에도 시간은 흐르므로
    만료는 검사가 언제 돌았는지가 아니라 시한을 넘겼는지로 정해야 한다.
    """
    # 뒤이은 접수·결재가 거절돼 그 트랜잭션이 되돌아가도 만료는 남아야 하므로 따로 커밋한다.
    connection.execute("BEGIN IMMEDIATE")
    with connection:
        connection.execute(
            "UPDATE mock_orders SET status = ? WHERE status = ? AND decision_required_by < ?",
            (OrderStatus.EXPIRED, OrderStatus.PENDING, datetime.now(UTC).isoformat()),
        )
