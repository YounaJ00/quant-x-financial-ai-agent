import re
from dataclasses import dataclass
from enum import StrEnum

from .guardrail_result import GuardrailResult, decide_risk_level
from .input_filter import mask_pii


class OutputAction(StrEnum):
    BLOCK = "BLOCK"
    REWRITE = "REWRITE"
    WARN = "WARN"


@dataclass(frozen=True)
class OutputRule:
    code: str
    pattern: re.Pattern[str]
    action: OutputAction


OUTPUT_RULES: tuple[OutputRule, ...] = (
    OutputRule(
        "GUARANTEE",
        re.compile(r"(수익|원금)[^.\n]{0,10}(보장|확실|틀림없)"),
        OutputAction.BLOCK,
    ),
    OutputRule(
        "RECOMMEND",
        # "증권사 15곳이 매수 추천을 냈다" 같은 전달 문장도 막힌다. 권유를 놓치면 규제 위반이고
        # 잘못 막으면 답변 하나를 다시 쓰면 되므로, 어미로 좁히지 않고 넓게 잡는다.
        re.compile(
            r"(매수|매도)(를|을)?\s*(추천|권장|하세요|하시기)|(사|팔)(세요|야 한다|아야 한다)"
        ),
        OutputAction.BLOCK,
    ),
    OutputRule(
        "CERTAIN",
        re.compile(r"(반드시|무조건|확실히)[^.\n]{0,10}(상승|하락|오를|내릴|급등|급락)"),
        OutputAction.REWRITE,
    ),
)

# 숫자열 중간에서 시작하지 못하게 막고 소수 부분을 정수 부분과 겹치지 않게 둔다.
# 둘 중 하나라도 빠지면 단위 없는 긴 숫자열에서 시작 위치마다 모든 분할을 다시 시도해,
# 매칭하는 동안 프로세스 전체가 멈춘다.
NUMBER_WITH_UNIT = re.compile(r"(?<![\d,])\d[\d,]*(?:\.\d+)?\s*(원|%|배|억|조)")
# "내부등급은 4등급"처럼 키워드 뒤에 조사가 붙는 문장이 많아서 조사도 허용한다.
# 값 뒤의 "등급"은 통째로 생략될 수 있다. "등급?"으로 두면 "급"만 생략돼 "내부등급은 4"를 놓친다.
INTERNAL_GRADE = re.compile(
    r"(내부\s*등급|신용\s*등급|리스크\s*등급)\s*(은|는|이|가|:)?\s*[0-9A-Fa-f]{1,2}\s*(?:등급)?"
)


def check_output(text: str, citation_count: int) -> GuardrailResult:
    """AI가 쓴 글이 사용자에게 나가기 전에 판정한다.

    PII와 내부등급은 그 부분만 가리고 내보낸다. 문장 전체를 버리면 나머지 분석까지 사라진다.
    수익 보장과 매매 권유는 통째로 막는다. 문제 문장만 지우면 결론의 근거가 끊긴 글이 남는다.
    """
    masked_text, issues = mask_pii(text)
    masked_text, has_internal_grade = mask_internal_grade(masked_text)
    if has_internal_grade:
        issues.append("INTERNAL_GRADE")

    matched_rules = [rule for rule in OUTPUT_RULES if rule.pattern.search(masked_text)]
    issues.extend(rule.code for rule in matched_rules)
    if citation_count == 0 and NUMBER_WITH_UNIT.search(masked_text):
        issues.append("NO_SOURCE")

    matched_actions = {rule.action for rule in matched_rules}
    return GuardrailResult(
        risk_level=decide_risk_level(issues, OutputAction.BLOCK in matched_actions),
        detected_issues=issues,
        filtered_text=masked_text,
        should_rewrite=OutputAction.REWRITE in matched_actions,
    )


def mask_internal_grade(text: str) -> tuple[str, bool]:
    masked_text, masked_count = INTERNAL_GRADE.subn("[GRADE_MASKED]", text)
    return masked_text, masked_count > 0
