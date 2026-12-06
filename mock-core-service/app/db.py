import logging
import sqlite3
from collections.abc import Iterator
from pathlib import Path

from app.config import settings

logger = logging.getLogger(__name__)

PROJECT_DIR = Path(__file__).resolve().parent.parent


def resolve_db_path() -> Path:
    db_path = Path(settings.mock_core_db_path)
    if not db_path.is_absolute():
        db_path = PROJECT_DIR / db_path
    return db_path


def connect() -> sqlite3.Connection:
    connection = sqlite3.connect(resolve_db_path())
    connection.row_factory = sqlite3.Row
    # 결재와 조회가 겹칠 때 'database is locked'로 바로 실패하지 않게 잠시 기다린다.
    connection.execute("PRAGMA busy_timeout=3000")
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def get_connection() -> Iterator[sqlite3.Connection]:
    connection = connect()
    try:
        yield connection
    finally:
        connection.close()


def init_db() -> None:
    db_path = resolve_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with connect() as connection:
        # WAL은 DB 파일에 남는 설정이라 처음 한 번만 바꾸면 된다. 쓰는 동안에도 읽기를 막지 않는다.
        connection.execute("PRAGMA journal_mode=WAL")
        connection.executescript((PROJECT_DIR / "schema.sql").read_text(encoding="utf-8"))
        account_count = connection.execute("SELECT COUNT(*) FROM mock_accounts").fetchone()[0]
        if account_count == 0:
            connection.executescript((PROJECT_DIR / "seed.sql").read_text(encoding="utf-8"))
            logger.info("시드 계좌를 넣었습니다")
