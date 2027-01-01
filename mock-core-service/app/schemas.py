from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class CamelCaseModel(BaseModel):
    # 파이썬 필드는 snake_case로 쓰고, JSON 키는 Spring Boot와 맞춰 camelCase로 주고받는다.
    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True)


class AccountResponse(CamelCaseModel):
    account_id: str
    account_number_masked: str
    holder_name_masked: str
    type: str
    opened_at: str
    is_active: bool


class BalanceResponse(CamelCaseModel):
    account_id: str
    balance_krw: int
    available_krw: int
    as_of: str


class OrderCreateRequest(CamelCaseModel):
    account_id: str
    ticker: str
    side: Literal["BUY", "SELL"]
    quantity: int = Field(gt=0)
    price: int = Field(gt=0)
    submitted_by: str
    research_report_id: int | None = None


class OrderResponse(CamelCaseModel):
    order_id: str
    account_id: str
    ticker: str
    side: str
    quantity: int
    price: int
    estimated_amount_krw: int
    status: str
    submitted_by: str
    research_report_id: int | None
    decided_by: str | None
    decided_at: str | None
    executed_at: str | None
    execution_price_krw: int | None
    actual_amount_krw: int | None
    reject_reason: str | None
    created_at: str
    decision_required_by: str
    is_duplicate: bool = False


class OrderApprovalRequest(CamelCaseModel):
    decided_by: str


class OrderRejectionRequest(CamelCaseModel):
    decided_by: str
    # 반려는 나중에 감사에서 이유를 물을 수 있어 사유를 비워 둘 수 없다.
    reason: str = Field(min_length=1)
