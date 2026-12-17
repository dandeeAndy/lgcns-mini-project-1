from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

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
    max_question_length: int = 500

    vector_db_host: str = "localhost"
    vector_db_port: int = 5432
    vector_db_name: str = "vectordb"
    vector_db_username: str = ""
    vector_db_password: SecretStr = SecretStr("")

    til_db_host: str = "localhost"
    til_db_port: int = 3306
    til_db_name: str = "til_db"
    til_db_readonly_username: str = ""
    til_db_readonly_password: SecretStr = SecretStr("")


@lru_cache
def get_settings() -> Settings:
    return Settings()
