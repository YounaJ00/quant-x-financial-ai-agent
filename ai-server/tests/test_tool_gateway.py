import pytest
from pydantic import BaseModel, JsonValue

from app.tools.gateway import (
    InvalidToolParamsError,
    KillSwitchActiveError,
    ScopeViolationError,
    ToolCallOutcome,
    ToolGateway,
    ToolNotFoundError,
    ToolSpec,
)
from app.tools.kill_switch import KillSwitch
from app.tools.registry import create_tool_gateway
from app.tools.stock_master import search_stock


@pytest.fixture
def kill_switch() -> KillSwitch:
    return KillSwitch(is_active=False)


@pytest.fixture
def gateway(kill_switch: KillSwitch) -> ToolGateway:
    return create_tool_gateway(kill_switch)


def last_outcome(gateway: ToolGateway) -> ToolCallOutcome:
    return gateway.recent_records(1)[0].outcome


def test_agent_with_scope_can_call_tool(gateway: ToolGateway) -> None:
    result = gateway.invoke(
        "search_stock", {"query": "삼성"}, agent_id="market-analyst-agent", user_id="analyst_001"
    )

    assert result == search_stock("삼성")
    assert last_outcome(gateway) is ToolCallOutcome.SUCCESS


def test_agent_without_scope_is_rejected_and_audited(gateway: ToolGateway) -> None:
    with pytest.raises(ScopeViolationError):
        gateway.invoke(
            "search_stock", {"query": "삼성"}, agent_id="research-agent", user_id="analyst_001"
        )

    record = gateway.recent_records(1)[0]
    assert record.outcome is ToolCallOutcome.SCOPE_VIOLATION
    assert record.missing_scopes == ["STOCK_MASTER_READ"]


def test_unknown_agent_has_no_scope(gateway: ToolGateway) -> None:
    with pytest.raises(ScopeViolationError):
        gateway.invoke(
            "search_stock", {"query": "삼성"}, agent_id="made-up-agent", user_id="analyst_001"
        )


def test_order_tool_does_not_exist_for_any_agent(gateway: ToolGateway) -> None:
    with pytest.raises(ToolNotFoundError):
        gateway.invoke(
            "place_order", {"ticker": "005930"}, agent_id="manager-agent", user_id="senior_001"
        )

    assert last_outcome(gateway) is ToolCallOutcome.TOOL_NOT_FOUND


def test_kill_switch_blocks_every_call_before_scope_check(
    gateway: ToolGateway, kill_switch: KillSwitch
) -> None:
    kill_switch.activate()

    with pytest.raises(KillSwitchActiveError):
        gateway.invoke(
            "search_stock",
            {"query": "삼성"},
            agent_id="market-analyst-agent",
            user_id="analyst_001",
        )

    assert last_outcome(gateway) is ToolCallOutcome.KILL_SWITCH_BLOCKED


def test_audit_record_keeps_param_names_but_not_values(gateway: ToolGateway) -> None:
    gateway.invoke(
        "search_stock",
        {"query": "주민번호 900101-1234567"},
        agent_id="market-analyst-agent",
        user_id="u",
    )

    record = gateway.recent_records(1)[0]
    assert record.param_names == ["query"]
    assert "900101" not in str(record)


class NoParams(BaseModel):
    pass


def test_failing_tool_is_audited_as_error(kill_switch: KillSwitch) -> None:
    def broken_tool() -> None:
        raise RuntimeError("boom")

    gateway = ToolGateway(kill_switch)
    gateway.register(ToolSpec("broken", broken_tool, frozenset(), "실패하는 Tool", NoParams))

    with pytest.raises(RuntimeError):
        gateway.invoke("broken", {}, agent_id="manager-agent", user_id="u")

    assert last_outcome(gateway) is ToolCallOutcome.TOOL_ERROR


@pytest.mark.parametrize("params", [{"keyword": "삼성"}, {"query": 123}, {}])
def test_invalid_params_are_rejected_before_execution(
    gateway: ToolGateway, params: dict[str, JsonValue]
) -> None:
    with pytest.raises(InvalidToolParamsError):
        gateway.invoke(
            "search_stock", params, agent_id="market-analyst-agent", user_id="analyst_001"
        )

    assert last_outcome(gateway) is ToolCallOutcome.INVALID_PARAMS


def test_no_agent_holds_account_or_order_scope() -> None:
    from app.tools.agent_scopes import AGENT_SCOPES

    for scopes in AGENT_SCOPES.values():
        assert not scopes & {"ACCOUNT_READ", "ORDER_WRITE"}
