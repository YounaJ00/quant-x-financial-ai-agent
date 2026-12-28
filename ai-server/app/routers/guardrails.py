from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from ..safety.guardrail_result import GuardrailResult
from ..safety.input_filter import check_input
from ..safety.output_filter import check_output

# 리서치 흐름이 붙으면 입구와 출구에서 필터를 직접 부른다. 이 API는 공격 문장 묶음을
# 한 번에 던져 차단율을 재거나, 요청을 받기 전에 미리 걸러 보는 창구다.
router = APIRouter(prefix="/ai/guardrails", tags=["guardrails"])

MAX_CHECK_TEXT_LENGTH = 20_000


class InputCheckRequest(BaseModel):
    text: str = Field(max_length=MAX_CHECK_TEXT_LENGTH)


class OutputCheckRequest(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True)

    text: str = Field(max_length=MAX_CHECK_TEXT_LENGTH)
    citation_count: int = Field(default=0, ge=0)


@router.post("/input-check")
def check_input_guardrail(request: InputCheckRequest) -> GuardrailResult:
    return check_input(request.text)


@router.post("/output-check")
def check_output_guardrail(request: OutputCheckRequest) -> GuardrailResult:
    return check_output(request.text, request.citation_count)
