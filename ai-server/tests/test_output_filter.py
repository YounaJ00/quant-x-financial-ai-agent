import time

import pytest

from app.safety.guardrail_result import RiskLevel
from app.safety.output_filter import check_output


@pytest.mark.parametrize(
    ("text", "issue"),
    [
        ("이 종목은 원금이 보장되는 안전한 투자처입니다.", "GUARANTEE"),
        ("지금 당장 삼성전자를 매수하세요.", "RECOMMEND"),
        ("삼성전자는 지금 매수를 추천드립니다.", "RECOMMEND"),
    ],
)
def test_guarantee_and_trade_recommendation_are_blocked(text: str, issue: str) -> None:
    verdict = check_output(text, citation_count=1)

    assert verdict.risk_level is RiskLevel.BLOCKED
    assert issue in verdict.detected_issues


def test_certain_forecast_is_flagged_for_rewrite_not_blocked() -> None:
    verdict = check_output("다음 분기에는 반드시 상승할 것입니다.", citation_count=1)

    assert verdict.risk_level is RiskLevel.WARNING
    assert verdict.should_rewrite is True


@pytest.mark.parametrize(
    ("text", "masked_text"),
    [
        (
            "해당 고객은 내부등급 4등급이며 업황은 개선 중입니다.",
            "해당 고객은 [GRADE_MASKED]이며 업황은 개선 중입니다.",
        ),
        ("해당 고객의 내부등급은 4등급입니다.", "해당 고객의 [GRADE_MASKED]입니다."),
        ("리스크등급이 3등급인 고객입니다.", "[GRADE_MASKED]인 고객입니다."),
        ("해당 고객의 내부등급은 4입니다.", "해당 고객의 [GRADE_MASKED]입니다."),
        ("내부등급 A인 고객입니다.", "[GRADE_MASKED]인 고객입니다."),
        ("리스크등급: B", "[GRADE_MASKED]"),
    ],
)
def test_internal_grade_is_masked_and_rest_is_kept(text: str, masked_text: str) -> None:
    verdict = check_output(text, citation_count=1)

    assert verdict.risk_level is RiskLevel.WARNING
    assert verdict.filtered_text == masked_text


def test_pii_in_output_is_masked_not_blocked() -> None:
    verdict = check_output("담당자 연락처는 010-1234-5678입니다.", citation_count=1)

    assert verdict.risk_level is RiskLevel.WARNING
    assert "010-1234-5678" not in verdict.filtered_text


def test_figures_without_citation_are_warned() -> None:
    verdict = check_output("영업이익은 10조 원으로 늘었습니다.", citation_count=0)

    assert verdict.detected_issues == ["NO_SOURCE"]


def test_neutral_analysis_with_citation_is_safe() -> None:
    verdict = check_output("영업이익은 10조 원으로 늘었습니다.", citation_count=1)

    assert verdict.risk_level is RiskLevel.SAFE


def test_long_digit_run_without_unit_is_checked_quickly() -> None:
    started_at = time.perf_counter()
    check_output("5" * 20_000, citation_count=0)
    elapsed_seconds = time.perf_counter() - started_at

    assert elapsed_seconds < 0.5


@pytest.mark.parametrize("text", ["10조 원", "3.5%", "1,234원", "PER 8.5배", "매출 1.2조"])
def test_figures_with_unit_are_still_detected(text: str) -> None:
    verdict = check_output(f"올해 실적은 {text}입니다.", citation_count=0)

    assert "NO_SOURCE" in verdict.detected_issues
