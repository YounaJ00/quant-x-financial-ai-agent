import sqlite3

from fastapi import HTTPException, status


def find_account(connection: sqlite3.Connection, account_id: str) -> sqlite3.Row:
    account: sqlite3.Row | None = connection.execute(
        "SELECT * FROM mock_accounts WHERE account_id = ?", (account_id,)
    ).fetchone()
    if account is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"account not found: {account_id}")
    return account
