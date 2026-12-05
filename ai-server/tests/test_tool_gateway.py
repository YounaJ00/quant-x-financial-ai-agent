import pytest

from app.tools.gateway import (
    ScopeViolationError,
    ToolCallOutcome,
    ToolGateway,
    ToolNotFoundError,
    ToolSpec,
)
from app.tools.registry import create_tool_gateway


@pytest.fixture
def gateway() -> ToolGateway:
    return create_tool_gateway()


def last_outcome(gateway: ToolGateway) -> ToolCallOutcome:
    return gateway.recent_records(1)[0].outcome


def test_agent_with_scope_can_call_tool(gateway):
    result = gateway.invoke("search_stock", {"query": "삼성"}, agent_id="market-analyst-agent", user_id="analyst_001")

    assert result[0]["ticker"] == "005930"
    assert last_outcome(gateway) is ToolCallOutcome.SUCCESS


def test_agent_without_scope_is_rejected_and_audited(gateway):
    with pytest.raises(ScopeViolationError):
        gateway.invoke("search_stock", {"query": "삼성"}, agent_id="research-agent", user_id="analyst_001")

    record = gateway.recent_records(1)[0]
    assert record.outcome is ToolCallOutcome.SCOPE_VIOLATION
    assert record.missing_scopes == ["STOCK_MASTER_READ"]


def test_unknown_agent_has_no_scope(gateway):
    with pytest.raises(ScopeViolationError):
        gateway.invoke("search_stock", {"query": "삼성"}, agent_id="made-up-agent", user_id="analyst_001")


def test_order_tool_does_not_exist_for_any_agent(gateway):
    with pytest.raises(ToolNotFoundError):
        gateway.invoke("place_order", {"ticker": "005930"}, agent_id="manager-agent", user_id="senior_001")

    assert last_outcome(gateway) is ToolCallOutcome.TOOL_NOT_FOUND


def test_audit_record_keeps_param_names_but_not_values(gateway):
    gateway.invoke("search_stock", {"query": "주민번호 900101-1234567"}, agent_id="market-analyst-agent", user_id="u")

    record = gateway.recent_records(1)[0]
    assert record.param_names == ["query"]
    assert "900101" not in str(record)


def test_failing_tool_is_audited_as_error():
    def broken_tool() -> None:
        raise RuntimeError("boom")

    gateway = ToolGateway()
    gateway.register(ToolSpec("broken", broken_tool, frozenset(), "실패하는 Tool"))

    with pytest.raises(RuntimeError):
        gateway.invoke("broken", {}, agent_id="manager-agent", user_id="u")

    assert last_outcome(gateway) is ToolCallOutcome.TOOL_ERROR


def test_no_agent_holds_account_or_order_scope():
    from app.tools.agent_scopes import AGENT_SCOPES

    for scopes in AGENT_SCOPES.values():
        assert not scopes & {"ACCOUNT_READ", "ORDER_WRITE"}
