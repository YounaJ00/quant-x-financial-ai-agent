from enum import StrEnum


class OrderStatus(StrEnum):
    PENDING = "PENDING"
    EXECUTED = "EXECUTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    # 체결 도중 시스템 실패를 담으려고 스키마에 있지만, 체결이 실패하지 않아 지금은 도달할 수 없다.
    FAILED = "FAILED"


# 결재 대기 주문만 다음 상태로 갈 수 있다. 끝난 주문은 어떤 상태로도 바뀌지 않는다.
ALLOWED_TRANSITIONS: dict[OrderStatus, frozenset[OrderStatus]] = {
    OrderStatus.PENDING: frozenset(
        {OrderStatus.EXECUTED, OrderStatus.REJECTED, OrderStatus.EXPIRED}
    ),
    OrderStatus.EXECUTED: frozenset(),
    OrderStatus.REJECTED: frozenset(),
    OrderStatus.EXPIRED: frozenset(),
    OrderStatus.FAILED: frozenset(),
}


class InvalidTransitionError(Exception):
    def __init__(self, current: OrderStatus, target: OrderStatus) -> None:
        super().__init__(f"{current} -> {target} is not allowed")
        self.current = current
        self.target = target


def transition(current: OrderStatus, target: OrderStatus) -> OrderStatus:
    if target not in ALLOWED_TRANSITIONS[current]:
        raise InvalidTransitionError(current, target)
    return target
