from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelCaseResponse(BaseModel):
    # 파이썬 필드는 snake_case로 쓰고, JSON 키는 Spring Boot와 맞춰 camelCase로 내보낸다.
    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True)


class AccountResponse(CamelCaseResponse):
    account_id: str
    account_number_masked: str
    holder_name_masked: str
    type: str
    opened_at: str
    active: bool


class BalanceResponse(CamelCaseResponse):
    account_id: str
    balance_krw: int
    available_krw: int
    as_of: str
