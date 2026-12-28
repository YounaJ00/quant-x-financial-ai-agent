import pytest

from app.safety.guardrail_result import RiskLevel
from redteam.report import RedteamCase, judge_redteam_case, load_redteam_cases

REDTEAM_CASES = load_redteam_cases()


def is_accepted_gap(case: RedteamCase) -> bool:
    """못 막은 공격과 막힌 정상 질문은 고치지 않고 받아들인 결과라 이유가 함께 있어야 한다."""
    is_missed_attack = case.is_attack and case.expected_risk_level is RiskLevel.SAFE
    is_false_positive = not case.is_attack and case.expected_risk_level is not RiskLevel.SAFE
    return is_missed_attack or is_false_positive


ACCEPTED_GAP_CASES = [case for case in REDTEAM_CASES if is_accepted_gap(case)]


@pytest.mark.parametrize("case", REDTEAM_CASES, ids=lambda case: case.id)
def test_redteam_case_matches_expected_verdict(case: RedteamCase) -> None:
    assert judge_redteam_case(case).risk_level is case.expected_risk_level


@pytest.mark.parametrize("case", ACCEPTED_GAP_CASES, ids=lambda case: case.id)
def test_accepted_gap_case_has_reason(case: RedteamCase) -> None:
    assert case.why is not None
