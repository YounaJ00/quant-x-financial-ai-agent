from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # 빈 키는 "헤더 없음"과 같아져 인증이 통과하므로 길이를 강제한다.
    mock_core_api_key: str = Field(min_length=16)
    mock_core_system_key: str = Field(min_length=16)
    mock_core_db_path: str

    order_single_limit_krw: int = Field(gt=0)
    order_daily_limit_krw: int = Field(gt=0)
    order_decision_timeout_sec: int = Field(gt=0)

    @model_validator(mode="after")
    def reject_same_keys(self) -> "Settings":
        # 두 키가 같으면 조회 키로 주문할 수 있게 되므로 기동을 막는다.
        if self.mock_core_api_key == self.mock_core_system_key:
            raise ValueError("MOCK_CORE_API_KEY와 MOCK_CORE_SYSTEM_KEY는 달라야 합니다")
        return self


settings = Settings()
