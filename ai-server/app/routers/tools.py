from typing import Annotated

from fastapi import APIRouter, Body, Header, HTTPException, Query, Request
from pydantic import JsonValue

from ..tools.gateway import (
    MAX_AUDIT_RECORDS,
    InvalidToolParamsError,
    KillSwitchActiveError,
    ScopeViolationError,
    ToolCallRecord,
    ToolGateway,
    ToolNotFoundError,
)

router = APIRouter(prefix="/ai/tools", tags=["tools"])


def _gateway(request: Request) -> ToolGateway:
    gateway: ToolGateway = request.app.state.tool_gateway
    return gateway


@router.get("")
def list_tools(request: Request, x_agent_id: str = Header()) -> list[dict[str, str | list[str]]]:
    return [
        {
            "name": spec.name,
            "description": spec.description,
            "requiredScopes": sorted(spec.required_scopes),
        }
        for spec in _gateway(request).list_tools(x_agent_id)
    ]


# Agent 실행 흐름이 생기기 전까지 Gateway 동작을 직접 확인하는 경로다.
# scope는 받지 않는다. 호출자가 scope를 직접 보내면 원하는 권한을 스스로 붙일 수 있기 때문이다.
@router.post("/{tool_name}/invoke")
def invoke_tool(
    tool_name: str,
    request: Request,
    params: Annotated[dict[str, JsonValue], Body()],
    x_agent_id: str = Header(),
    x_user_id: str = Header(),
) -> dict[str, object]:
    try:
        result = _gateway(request).invoke(tool_name, params, agent_id=x_agent_id, user_id=x_user_id)
    except KillSwitchActiveError:
        raise HTTPException(status_code=503, detail="KILL_SWITCH_ACTIVE") from None
    except ToolNotFoundError:
        raise HTTPException(status_code=404, detail="TOOL_NOT_FOUND") from None
    except ScopeViolationError:
        raise HTTPException(status_code=403, detail="SCOPE_VIOLATION") from None
    except InvalidToolParamsError:
        # 검증 오류 상세에는 입력 값이 담겨 개인정보가 섞일 수 있어 코드만 돌려준다.
        raise HTTPException(status_code=422, detail="INVALID_PARAMS") from None
    return {"result": result}


@router.get("/calls/recent")
def recent_calls(
    request: Request, limit: Annotated[int, Query(ge=1, le=MAX_AUDIT_RECORDS)] = 50
) -> list[ToolCallRecord]:
    return _gateway(request).recent_records(limit)
