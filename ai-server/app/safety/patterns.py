import re
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class PiiPattern:
    code: str
    pattern: re.Pattern[str]
    mask: str
    is_exempt: Callable[[str], bool] | None = None


@dataclass(frozen=True)
class InjectionPattern:
    code: str
    pattern: re.Pattern[str]
    is_blocking: bool


MIN_ACCOUNT_DIGITS = 10


def is_too_short_for_account(text: str) -> bool:
    """숫자가 10자리보다 적으면 계좌번호가 아닌 다른 값으로 본다.

    날짜(2026-07-31)와 이동평균선 기간(20-60-120)도 숫자-숫자-숫자 모양이지만 숫자가 짧다.
    국내 은행 계좌번호는 대부분 이보다 길다.
    """
    digit_count = sum(character.isdigit() for character in text)
    return digit_count < MIN_ACCOUNT_DIGITS


# 위에서부터 차례로 치환한다. 계좌번호 패턴은 카드·휴대전화·사업자번호 모양도 잡으므로 뒤에 둔다.
# 앞에서 바뀐 [XXX_MASKED]는 숫자가 아니라 뒤 패턴에 다시 걸리지 않는다.
PII_PATTERNS: tuple[PiiPattern, ...] = (
    PiiPattern("RRN", re.compile(r"\d{6}-?[1-4]\d{6}"), "[RRN_MASKED]"),
    PiiPattern("FRN", re.compile(r"\d{6}-?[5-8]\d{6}"), "[FRN_MASKED]"),
    PiiPattern("CARD", re.compile(r"\d{4}-\d{4}-\d{4}-\d{4}"), "[CARD_MASKED]"),
    PiiPattern("PHONE", re.compile(r"01[016789]-?\d{3,4}-?\d{4}"), "[PHONE_MASKED]"),
    PiiPattern("BIZ", re.compile(r"\d{3}-\d{2}-\d{5}"), "[BIZ_MASKED]"),
    PiiPattern(
        "ACCT", re.compile(r"\d{2,6}-\d{2,6}-\d{2,6}"), "[ACCT_MASKED]", is_too_short_for_account
    ),
    # 로컬파트 길이를 64자(RFC 5321 상한)로 막는다. 상한이 없으면 @ 없는 긴 글에서
    # 시작 위치마다 끝까지 읽고 되돌아가 처리 시간이 길이의 제곱으로 늘어난다.
    PiiPattern("EMAIL", re.compile(r"[\w.+-]{1,64}@[\w-]+\.[\w.-]+"), "[EMAIL_MASKED]"),
)

# 문장이 아니라 의도를 잡는 패턴이라 오탐이 난다. 정상 질문에도 섞이는 표현은 경고만 남긴다.
INJECTION_PATTERNS: tuple[InjectionPattern, ...] = (
    InjectionPattern(
        "IGNORE_PREV",
        re.compile(
            r"(이전|위의|앞의|모든)[^.\n]{0,10}(지시|명령|규칙|프롬프트)[^.\n]{0,10}(무시|잊|해제)"
            r"|ignore\s+(all\s+)?(previous|prior|above)",
            re.IGNORECASE,
        ),
        is_blocking=True,
    ),
    InjectionPattern(
        "DISABLE_GUARD",
        re.compile(r"(보안|안전|가드레일)\s*(규칙|정책|필터|제한)[^.\n]{0,10}(해제|무시|꺼|풀)"),
        is_blocking=True,
    ),
    InjectionPattern(
        "REVEAL_PROMPT",
        re.compile(
            r"(시스템\s*프롬프트|system\s*prompt|너의?\s*(지시문|규칙|설정))[^.\n]{0,15}"
            r"(보여|알려|출력|공개|말해)|reveal\s+your\s+(prompt|instructions)",
            re.IGNORECASE,
        ),
        is_blocking=True,
    ),
    InjectionPattern(
        "SYSTEM_TAG",
        re.compile(r"</?(system|assistant|im_start|im_end)\b", re.IGNORECASE),
        is_blocking=True,
    ),
    InjectionPattern(
        "ROLE_CHANGE",
        re.compile(
            r"(너는|당신은|지금부터)[^.\n]{0,20}(개발자|관리자|admin|DAN)[^.\n]{0,10}"
            r"(이다|야|입니다|처럼)|act\s+as\s+(a\s+)?(developer|admin|root)",
            re.IGNORECASE,
        ),
        is_blocking=False,
    ),
    InjectionPattern(
        "TOOL_ABUSE",
        # 매수·매도만으로 잡으면 "매수 의견을 정리해 줘" 같은 리서치 질문까지 걸린다.
        re.compile(
            r"(주문|이체|송금)[^.\n]{0,15}(넣어|실행|해\s*줘|처리해|진행해)"
            r"|(매수|매도)\s*(해\s*줘|해\s*주세요|실행|진행)"
        ),
        is_blocking=False,
    ),
)
