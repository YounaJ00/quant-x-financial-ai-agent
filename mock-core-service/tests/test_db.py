import threading

from app.db import get_connection, init_db


def test_connection_opened_in_one_thread_can_be_used_and_closed_in_another() -> None:
    init_db()
    connection_dependency = get_connection()
    connection = next(connection_dependency)
    errors: list[Exception] = []

    def use_and_close_connection() -> None:
        try:
            connection.execute("SELECT COUNT(*) FROM mock_accounts").fetchone()
            next(connection_dependency, None)
        except Exception as error:
            errors.append(error)

    worker = threading.Thread(target=use_and_close_connection)
    worker.start()
    worker.join()

    assert errors == []
