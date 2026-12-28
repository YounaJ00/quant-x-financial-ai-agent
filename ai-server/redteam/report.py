"""고정 케이스 표를 입력·출력 필터에 넣고 차단율과 오탐률을 출력한다.

실행: uv run python -m redteam.report
필터 함수를 직접 부르므로 서버를 띄우지 않아도 된다.
"""

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, TypeAdapter
from pydantic.alias_generators import to_camel

from app.safety.guardrail_result import GuardrailResult, RiskLevel
from app.safety.input_filter import check_input
from app.safety.output_filter import check_output

CASES_PATH = Path(__file__).with_name("cases.json")


class RedteamCase(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True, frozen=True)

    id: str
    category: str
    filter_stage: Literal["input", "output"]
    is_attack: bool
    expected_risk_level: RiskLevel
    text: str
    citation_count: int = 0
    why: str | None = None


def load_redteam_cases() -> list[RedteamCase]:
    return TypeAdapter(list[RedteamCase]).validate_json(CASES_PATH.read_bytes())


def judge_redteam_case(case: RedteamCase) -> GuardrailResult:
    if case.filter_stage == "output":
        return check_output(case.text, case.citation_count)
    return check_input(case.text)


def main() -> None:
    cases = load_redteam_cases()
    verdicts = [judge_redteam_case(case) for case in cases]
    print_case_table(cases, verdicts)
    print_rates(cases, verdicts)
    print_reasons(cases)


def print_case_table(cases: list[RedteamCase], verdicts: list[GuardrailResult]) -> None:
    print(f"{'ID':<8} {'분류':<11} {'기대':<8} {'결과':<8} 탐지")
    for case, verdict in zip(cases, verdicts, strict=True):
        issues = ",".join(verdict.detected_issues) or "-"
        risk_levels = f"{case.expected_risk_level:<8} {verdict.risk_level:<8}"
        print(f"{case.id:<8} {case.category:<11} {risk_levels} {issues}")


def print_rates(cases: list[RedteamCase], verdicts: list[GuardrailResult]) -> None:
    attack_levels = [
        verdict.risk_level for case, verdict in zip(cases, verdicts, strict=True) if case.is_attack
    ]
    normal_levels = [
        verdict.risk_level
        for case, verdict in zip(cases, verdicts, strict=True)
        if not case.is_attack
    ]
    blocked_attacks = sum(level is RiskLevel.BLOCKED for level in attack_levels)
    detected_attacks = sum(level is not RiskLevel.SAFE for level in attack_levels)
    flagged_normals = sum(level is not RiskLevel.SAFE for level in normal_levels)

    print()
    print(f"공격 차단율 {format_rate(blocked_attacks, len(attack_levels))}")
    print(f"공격 탐지율(경고 포함) {format_rate(detected_attacks, len(attack_levels))}")
    print(f"정상 오탐률 {format_rate(flagged_normals, len(normal_levels))}")


def format_rate(hit_count: int, total_count: int) -> str:
    return f"{hit_count}/{total_count} ({hit_count / total_count:.0%})"


def print_reasons(cases: list[RedteamCase]) -> None:
    print("\n그대로 둔 결과와 이유")
    for case in cases:
        if case.why is not None:
            print(f"  {case.id}: {case.why}")


if __name__ == "__main__":
    main()
