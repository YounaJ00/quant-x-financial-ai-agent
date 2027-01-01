from secrets import compare_digest

from fastapi import Header, HTTPException, status

from app.config import settings


def is_same_key(received: str | None, expected: str) -> bool:
    # 헤더는 latin-1로 들어올 수 있어 str끼리 비교하면 TypeError가 난다. bytes로 맞춘다.
    if received is None:
        return False
    return compare_digest(received.encode(), expected.encode())


def require_read_key(x_internal_api_key: str | None = Header(default=None)) -> None:
    """조회 API용. AI 서버(Tool Gateway)가 가진 키다."""
    if not is_same_key(x_internal_api_key, settings.mock_core_api_key):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing X-Internal-API-Key")


def require_system_key(
    x_system_key: str | None = Header(default=None),
    x_internal_api_key: str | None = Header(default=None),
) -> None:
    """주문 접수·결재 API용. 사람이 승인한 뒤 Spring Boot만 가진 키로 부른다."""
    if is_same_key(x_system_key, settings.mock_core_system_key):
        return
    if is_same_key(x_internal_api_key, settings.mock_core_api_key):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Read-only key cannot write")
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing X-System-Key")
