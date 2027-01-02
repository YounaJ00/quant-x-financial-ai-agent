import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status

from app.auth import require_system_key
from app.db import get_connection
from app.order_decisions import approve_order, reject_order
from app.order_service import OrderConflictError, create_order, read_order
from app.order_status import InvalidTransitionError
from app.schemas import (
    OrderApprovalRequest,
    OrderCreateRequest,
    OrderRejectionRequest,
    OrderResponse,
)

DbConnection = Annotated[sqlite3.Connection, Depends(get_connection)]

router = APIRouter(prefix="/core/orders", tags=["orders"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_system_key)],
)
def submit_order(
    request: OrderCreateRequest,
    response: Response,
    connection: DbConnection,
    idempotency_key: Annotated[str, Header(alias="X-Idempotency-Key", min_length=1)],
) -> OrderResponse:
    try:
        order = create_order(connection, request, idempotency_key)
    except OrderConflictError as error:
        raise to_order_conflict_exception(error) from error
    # 같은 키로 다시 들어온 요청은 새로 만든 게 아니라서 201이 아니라 200이다.
    if order.is_duplicate:
        response.status_code = status.HTTP_200_OK
    return order


@router.get("/{order_id}", dependencies=[Depends(require_system_key)])
def read(order_id: str, connection: DbConnection) -> OrderResponse:
    # Agent 권한 매트릭스에 주문을 읽는 scope가 없어 조회 키로는 열지 않는다.
    # 사내 결재 기록과 맞춰 보는 Spring Boot만 읽는다.
    return read_order(connection, order_id)


@router.post("/{order_id}/approve", dependencies=[Depends(require_system_key)])
def approve(
    order_id: str, request: OrderApprovalRequest, connection: DbConnection
) -> OrderResponse:
    try:
        return approve_order(connection, order_id, request.decided_by)
    except InvalidTransitionError as error:
        raise to_conflict_exception(error) from error
    except OrderConflictError as error:
        raise to_order_conflict_exception(error) from error


@router.post("/{order_id}/reject", dependencies=[Depends(require_system_key)])
def reject(
    order_id: str, request: OrderRejectionRequest, connection: DbConnection
) -> OrderResponse:
    try:
        return reject_order(connection, order_id, request.decided_by, request.reason)
    except InvalidTransitionError as error:
        raise to_conflict_exception(error) from error


def to_conflict_exception(error: InvalidTransitionError) -> HTTPException:
    return HTTPException(
        status.HTTP_409_CONFLICT,
        {"error": "INVALID_TRANSITION", "fromStatus": error.current, "toStatus": error.target},
    )


def to_order_conflict_exception(error: OrderConflictError) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, {"error": error.code, **error.details})
