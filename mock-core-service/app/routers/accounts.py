import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends

from app.accounts import find_account
from app.auth import require_read_key
from app.clock import now_iso
from app.db import get_connection
from app.schemas import AccountResponse, BalanceResponse

DbConnection = Annotated[sqlite3.Connection, Depends(get_connection)]

router = APIRouter(
    prefix="/core/accounts", tags=["accounts"], dependencies=[Depends(require_read_key)]
)


@router.get("/{account_id}")
def read_account(account_id: str, connection: DbConnection) -> AccountResponse:
    account = find_account(connection, account_id)
    # 계좌번호와 이름은 DB에 마스킹된 채로 들어 있어 원본이 응답에 섞일 수 없다.
    return AccountResponse(
        account_id=account["account_id"],
        account_number_masked=account["account_number_masked"],
        holder_name_masked=account["holder_name_masked"],
        type=account["type"],
        opened_at=account["opened_at"],
        is_active=bool(account["active"]),
    )


@router.get("/{account_id}/balance")
def read_balance(account_id: str, connection: DbConnection) -> BalanceResponse:
    account = find_account(connection, account_id)
    return BalanceResponse(
        account_id=account["account_id"],
        balance_krw=account["balance_krw"],
        available_krw=account["available_krw"],
        as_of=now_iso(),
    )
