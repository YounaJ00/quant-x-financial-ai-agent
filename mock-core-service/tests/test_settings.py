import pytest
from pydantic import ValidationError

from app.config import Settings


def test_same_read_and_system_keys_fail_startup() -> None:
    same_key = "same-key-0123456789"

    with pytest.raises(ValidationError):
        Settings(
            mock_core_api_key=same_key, mock_core_system_key=same_key, mock_core_db_path="x.db"
        )


def test_empty_key_fails_startup() -> None:
    with pytest.raises(ValidationError):
        Settings(
            mock_core_api_key="",
            mock_core_system_key="system-key-0123456789",
            mock_core_db_path="x.db",
        )
