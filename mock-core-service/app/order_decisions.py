import sqlite3

from app.accounts import find_account
from app.clock import now_iso
from app.order_service import (
    OrderConflictError,
    expire_overdue_orders,
    find_order,
    to_order_response,
)
from app.order_status import OrderStatus, transition
from app.schemas import OrderResponse


def approve_order(connection: sqlite3.Connection, order_id: str, decided_by: str) -> OrderResponse:
    """결재 대기 주문을 체결하고 체결 금액만큼 주문 가능 금액을 바꾼다."""
    expire_overdue_orders(connection)
    connection.execute("BEGIN IMMEDIATE")
    with connection:
        order = find_order(connection, order_id)
        transition(OrderStatus(order["status"]), OrderStatus.EXECUTED)
        validate_order_execution(connection, order)
        execute_order(connection, order, decided_by)
    return to_order_response(find_order(connection, order_id))


def reject_order(
    connection: sqlite3.Connection, order_id: str, decided_by: str, reason: str
) -> OrderResponse:
    expire_overdue_orders(connection)
    connection.execute("BEGIN IMMEDIATE")
    with connection:
        order = find_order(connection, order_id)
        transition(OrderStatus(order["status"]), OrderStatus.REJECTED)
        connection.execute(
            """
            UPDATE mock_orders
               SET status = ?, decided_by = ?, decided_at = ?, reject_reason = ?
             WHERE order_id = ?
            """,
            (OrderStatus.REJECTED, decided_by, now_iso(), reason, order_id),
        )
    return to_order_response(find_order(connection, order_id))


def validate_order_execution(connection: sqlite3.Connection, order: sqlite3.Row) -> None:
    # 접수 때 본 잔고·계좌 상태는 결재 시점과 다를 수 있다. 결재 대기 금액을 미리 잡아 두지
    # 않으므로, 같은 계좌의 다른 주문이 먼저 체결됐거나 계좌가 막혔을 수 있다.
    account = find_account(connection, order["account_id"])
    if not account["active"]:
        raise OrderConflictError("ACCOUNT_INACTIVE", {"accountId": order["account_id"]})

    order_amount = order["estimated_amount_krw"]
    if order["side"] == "BUY" and account["available_krw"] < order_amount:
        raise OrderConflictError(
            "INSUFFICIENT_BALANCE",
            {"available": account["available_krw"], "requested": order_amount},
        )


def execute_order(connection: sqlite3.Connection, order: sqlite3.Row, decided_by: str) -> None:
    # 체결가는 주문가 그대로 둔다. 실제로는 체결 시점 시세에 따라 달라질 수 있다.
    executed_at = now_iso()
    connection.execute(
        """
        UPDATE mock_orders
           SET status = ?, decided_by = ?, decided_at = ?, executed_at = ?,
               execution_price_krw = price, actual_amount_krw = estimated_amount_krw
         WHERE order_id = ?
        """,
        (OrderStatus.EXECUTED, decided_by, executed_at, executed_at, order["order_id"]),
    )
    amount = order["estimated_amount_krw"]
    available_change = -amount if order["side"] == "BUY" else amount
    connection.execute(
        "UPDATE mock_accounts SET available_krw = available_krw + ? WHERE account_id = ?",
        (available_change, order["account_id"]),
    )
