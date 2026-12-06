import logging
import time
import uuid
from collections import deque
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from enum import StrEnum

from pydantic import BaseModel, JsonValue, ValidationError

from .agent_scopes import find_agent_scopes
from .kill_switch import KillSwitch

logger = logging.getLogger(__name__)

MAX_AUDIT_RECORDS = 1000


class ToolCallOutcome(StrEnum):
    SUCCESS = "SUCCESS"
    TOOL_ERROR = "TOOL_ERROR"
    TOOL_NOT_FOUND = "TOOL_NOT_FOUND"
    INVALID_PARAMS = "INVALID_PARAMS"
    SCOPE_VIOLATION = "SCOPE_VIOLATION"
    KILL_SWITCH_BLOCKED = "KILL_SWITCH_BLOCKED"


class ToolNotFoundError(Exception):
    pass


class ScopeViolationError(Exception):
    pass


class InvalidToolParamsError(Exception):
    pass


class KillSwitchActiveError(Exception):
    pass


@dataclass(frozen=True)
class ToolSpec:
    name: str
    func: Callable[..., object]
    required_scopes: frozenset[str]
    description: str
    params_model: type[BaseModel]


@dataclass(frozen=True)
class ToolCallRecord:
    tool_name: str
    agent_id: str
    user_id: str
    outcome: ToolCallOutcome
    param_names: list[str]
    duration_ms: int = 0
    missing_scopes: list[str] = field(default_factory=list)
    record_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = field(default_factory=time.time)


class ToolGateway:
    """Agent가 Tool을 부르는 유일한 입구다.

    검사 순서는 Kill Switch → Tool 존재 → scope → 인자이고, 모든 결과를 감사 기록으로 남긴다.
    """

    def __init__(self, kill_switch: KillSwitch) -> None:
        self._kill_switch = kill_switch
        self._tools: dict[str, ToolSpec] = {}
        self._audit_records: deque[ToolCallRecord] = deque(maxlen=MAX_AUDIT_RECORDS)

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise ValueError(f"Tool already registered: {spec.name}")
        self._tools[spec.name] = spec

    def list_tools(self, agent_id: str) -> list[ToolSpec]:
        agent_scopes = find_agent_scopes(agent_id)
        return [spec for spec in self._tools.values() if spec.required_scopes <= agent_scopes]

    def invoke(
        self, tool_name: str, params: dict[str, JsonValue], *, agent_id: str, user_id: str
    ) -> object:
        # 감사 기록에는 인자 값 대신 이름만 남긴다. 값에 개인정보가 섞일 수 있어서다.
        def record(
            outcome: ToolCallOutcome, *, duration_ms: int = 0, missing_scopes: Sequence[str] = ()
        ) -> None:
            self._record(
                ToolCallRecord(
                    tool_name,
                    agent_id,
                    user_id,
                    outcome,
                    sorted(params),
                    duration_ms=duration_ms,
                    missing_scopes=list(missing_scopes),
                )
            )

        if self._kill_switch.is_active:
            record(ToolCallOutcome.KILL_SWITCH_BLOCKED)
            raise KillSwitchActiveError()

        spec = self._tools.get(tool_name)
        if spec is None:
            record(ToolCallOutcome.TOOL_NOT_FOUND)
            raise ToolNotFoundError(tool_name)

        missing_scopes = sorted(spec.required_scopes - find_agent_scopes(agent_id))
        if missing_scopes:
            record(ToolCallOutcome.SCOPE_VIOLATION, missing_scopes=missing_scopes)
            raise ScopeViolationError(missing_scopes)

        # 인자 검사는 scope 다음이다. 권한 없는 Agent에게 Tool의 인자 모양을 알려 주지 않는다.
        try:
            validated_params = spec.params_model.model_validate(params)
        except ValidationError:
            record(ToolCallOutcome.INVALID_PARAMS)
            raise InvalidToolParamsError(tool_name) from None

        started_at = time.monotonic()
        try:
            result = spec.func(**validated_params.model_dump())
        except Exception:
            record(ToolCallOutcome.TOOL_ERROR, duration_ms=_elapsed_ms(started_at))
            raise
        record(ToolCallOutcome.SUCCESS, duration_ms=_elapsed_ms(started_at))
        return result

    def recent_records(self, limit: int) -> list[ToolCallRecord]:
        return list(self._audit_records)[-limit:]

    def _record(self, record: ToolCallRecord) -> None:
        self._audit_records.append(record)
        logger.info(
            "tool_call tool=%s agent=%s user=%s outcome=%s missing=%s",
            record.tool_name,
            record.agent_id,
            record.user_id,
            record.outcome.value,
            record.missing_scopes,
        )


def _elapsed_ms(started_at: float) -> int:
    return int((time.monotonic() - started_at) * 1000)
