import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status

from app.auth import require_system_key
from app.db import get_connection
from app.order_service import OrderConflictError, create_order
from app.schemas import OrderCreateRequest, OrderResponse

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
        raise HTTPException(
            status.HTTP_409_CONFLICT, {"error": error.code, **error.details}
        ) from error
    # 같은 키로 다시 들어온 요청은 새로 만든 게 아니라서 201이 아니라 200이다.
    if order.is_duplicate:
        response.status_code = status.HTTP_200_OK
    return order
