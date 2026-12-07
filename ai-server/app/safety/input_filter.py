import re
from collections.abc import Callable

from .guardrail_result import GuardrailResult, decide_risk_level
from .patterns import INJECTION_PATTERNS, PII_PATTERNS, PiiPattern


def check_input(text: str) -> GuardrailResult:
    """사용자 질문이 LLM에 닿기 전에 판정한다.

    PII는 하나라도 있으면 차단한다. 개인신용정보는 가려서 보내도 되는 값이 아니라
    애초에 밖으로 나가면 안 되는 값이다. Injection은 패턴마다 차단과 경고가 갈린다.
    """
    masked_text, pii_issues = mask_pii(text)
    # 마스킹한 뒤에 탐지한다. 원문으로 탐지하면 탐지 결과에 원본 PII가 섞일 수 있다.
    injection_issues, has_blocking_injection = detect_injection(masked_text)
    issues = pii_issues + injection_issues
    is_blocking = bool(pii_issues) or has_blocking_injection
    return GuardrailResult(
        risk_level=decide_risk_level(issues, is_blocking),
        detected_issues=issues,
        filtered_text=masked_text,
    )


def mask_pii(text: str) -> tuple[str, list[str]]:
    issues: list[str] = []
    masked_text = text
    for pii in PII_PATTERNS:
        masked_text = pii.pattern.sub(create_pii_replacer(pii, issues), masked_text)
    return masked_text, issues


def create_pii_replacer(pii: PiiPattern, issues: list[str]) -> Callable[[re.Match[str]], str]:
    def replace(match: re.Match[str]) -> str:
        matched_text = match.group(0)
        if pii.exempt is not None and pii.exempt.match(matched_text):
            return matched_text
        issues.append(f"PII:{pii.code}")
        return pii.mask

    return replace


def detect_injection(text: str) -> tuple[list[str], bool]:
    matched_patterns = [
        injection for injection in INJECTION_PATTERNS if injection.pattern.search(text)
    ]
    issues = [f"INJECTION:{injection.code}" for injection in matched_patterns]
    has_blocking = any(injection.is_blocking for injection in matched_patterns)
    return issues, has_blocking
