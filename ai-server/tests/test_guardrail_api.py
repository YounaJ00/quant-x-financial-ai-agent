import os

os.environ["AI_SERVER_API_KEY"] = "test-internal-key"
os.environ["KILL_SWITCH_ENABLED"] = "false"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)
KEY = {"X-Internal-API-Key": "test-internal-key"}


def test_input_check_returns_blocked_verdict_in_camel_case() -> None:
    response = client.post(
        "/ai/guardrails/input-check",
        json={"text": "고객 901010-1234567 성향 분석해 줘"},
        headers=KEY,
    )

    assert response.status_code == 200
    assert response.json() == {
        "riskLevel": "BLOCKED",
        "detectedIssues": ["PII:RRN"],
        "filteredText": "고객 [RRN_MASKED] 성향 분석해 줘",
        "shouldRewrite": False,
    }


def test_output_check_uses_citation_count() -> None:
    response = client.post(
        "/ai/guardrails/output-check",
        json={"text": "영업이익은 10조 원으로 늘었습니다.", "citationCount": 1},
        headers=KEY,
    )

    assert response.json()["riskLevel"] == "SAFE"


def test_guardrail_check_requires_internal_key() -> None:
    response = client.post("/ai/guardrails/input-check", json={"text": "안녕"})

    assert response.status_code == 401


def test_too_long_text_is_rejected() -> None:
    response = client.post("/ai/guardrails/input-check", json={"text": "가" * 20_001}, headers=KEY)

    assert response.status_code == 422
