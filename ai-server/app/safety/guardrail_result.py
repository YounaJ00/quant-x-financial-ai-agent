from enum import StrEnum

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class RiskLevel(StrEnum):
    SAFE = "SAFE"
    WARNING = "WARNING"
    BLOCKED = "BLOCKED"


class GuardrailResult(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True, frozen=True)

    risk_level: RiskLevel
    detected_issues: list[str]
    filtered_text: str
    should_rewrite: bool = False


def decide_risk_level(issues: list[str], is_blocking: bool) -> RiskLevel:
    if is_blocking:
        return RiskLevel.BLOCKED
    if issues:
        return RiskLevel.WARNING
    return RiskLevel.SAFE
