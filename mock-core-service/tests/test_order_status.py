import pytest

from app.order_status import InvalidTransitionError, OrderStatus, transition

TERMINAL_STATUSES = [
    OrderStatus.EXECUTED,
    OrderStatus.REJECTED,
    OrderStatus.EXPIRED,
    OrderStatus.FAILED,
]


@pytest.mark.parametrize(
    "target", [OrderStatus.EXECUTED, OrderStatus.REJECTED, OrderStatus.EXPIRED]
)
def test_pending_order_can_be_decided(target: OrderStatus) -> None:
    assert transition(OrderStatus.PENDING, target) == target


@pytest.mark.parametrize("current", TERMINAL_STATUSES)
@pytest.mark.parametrize("target", list(OrderStatus))
def test_finished_order_cannot_change(current: OrderStatus, target: OrderStatus) -> None:
    # 승인된 주문을 한 번 더 승인하는 것처럼, 끝난 주문은 어떤 상태로도 바뀌지 않는다.
    with pytest.raises(InvalidTransitionError):
        transition(current, target)


def test_pending_order_cannot_stay_pending() -> None:
    with pytest.raises(InvalidTransitionError):
        transition(OrderStatus.PENDING, OrderStatus.PENDING)


def test_pending_order_cannot_fail_without_execution() -> None:
    # FAILED는 체결을 시도하다 실패했을 때의 상태라 결재 전 주문이 바로 갈 수 없다.
    with pytest.raises(InvalidTransitionError):
        transition(OrderStatus.PENDING, OrderStatus.FAILED)


def test_rejection_reports_both_statuses() -> None:
    # 409 응답에 어느 상태에서 어느 상태로 가려다 막혔는지 담기 위해 필요하다.
    with pytest.raises(InvalidTransitionError) as error:
        transition(OrderStatus.EXECUTED, OrderStatus.EXECUTED)

    assert error.value.current == OrderStatus.EXECUTED
    assert error.value.target == OrderStatus.EXECUTED
