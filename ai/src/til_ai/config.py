from functools import lru_cache
from pathlib import Path
from typing import Self
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeInt,
    PositiveFloat,
    PositiveInt,
    SecretStr,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class TutorSettings(BaseModel):
    """학습 튜터 에이전트만 쓰는 값. `.env`에서는 `TUTOR__MAX_MODEL_CALLS`처럼 쓴다."""

    model_config = ConfigDict(extra="forbid")

    max_question_length: PositiveInt = 500
    max_model_calls: int = Field(default=4, ge=2)
    max_history_chars: NonNegativeInt = 60_000
    timezone: str = Field(default="Asia/Seoul", validate_default=True)
    recent_tils_max_days: PositiveInt = 90
    recent_tils_limit: PositiveInt = 50

    @field_validator("timezone")
    @classmethod
    def _known_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError(f"TUTOR__TIMEZONE의 시간대 {value!r}를 찾을 수 없습니다.") from exc
        return value


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        extra="ignore",
        env_ignore_empty=True,
        env_nested_delimiter="__",
    )

    app_env: str = "prod"
    ai_internal_token: SecretStr = SecretStr("")

    openai_api_key: SecretStr = SecretStr("")
    chat_model: str = "gpt-4o-mini"
    chat_temperature: float = 0.3
    chat_max_tokens: int = 800
    chat_timeout_seconds: float = 12.0
    chat_max_retries: int = 1
    chat_stream_chunk_timeout_seconds: float = 30.0
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    embedding_timeout_seconds: PositiveFloat = 5.0
    embedding_max_retries: NonNegativeInt = 1

    chunk_size: PositiveInt = 600
    chunk_overlap: NonNegativeInt = 80
    retrieval_k: PositiveInt = 4
    retrieval_score_threshold: float = Field(default=0.33, ge=0.0, le=1.0)

    vector_db_host: str = "localhost"
    vector_db_port: int = 5432
    vector_db_name: str = "vectordb"
    vector_db_username: str = "til_vector"
    vector_db_password: SecretStr = SecretStr("")
    vector_db_timeout_seconds: PositiveFloat = 3.0
    vector_table_name: str = "til_chunk"

    til_db_host: str = "localhost"
    til_db_port: int = 3306
    til_db_name: str = "til_db"
    til_db_readonly_username: str = ""
    til_db_readonly_password: SecretStr = SecretStr("")
    til_db_timeout_seconds: PositiveFloat = 3.0

    tutor: TutorSettings = TutorSettings()

    @model_validator(mode="after")
    def _overlap_is_smaller_than_chunk(self) -> Self:
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP은 CHUNK_SIZE보다 작아야 합니다.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


def require_openai_api_key(settings: Settings) -> SecretStr:
    """OpenAI를 부르는 부품을 만들 때 키를 꺼낸다. 키가 비었으면 RuntimeError를 낸다."""
    if not settings.openai_api_key.get_secret_value():
        raise RuntimeError("OPENAI_API_KEY가 비어 있습니다. 루트 .env에 키를 넣어 주세요.")
    return settings.openai_api_key
