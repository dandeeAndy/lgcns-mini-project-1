import os
from zoneinfo import ZoneInfoNotFoundError

import pytest
from pydantic import ValidationError

from til_ai import config
from til_ai.config import Settings, TutorSettings


@pytest.fixture(autouse=True)
def clear_settings_env(monkeypatch):
    """셸에 설정 이름의 환경 변수가 있어도 기본값을 검사할 수 있게 모두 지운다."""
    fields = set(Settings.model_fields)
    for name in list(os.environ):
        if name.lower() in fields or name.upper().startswith("TUTOR__"):
            monkeypatch.delenv(name)


def test_rag_defaults():
    settings = Settings(_env_file=None)

    assert (settings.chunk_size, settings.chunk_overlap) == (600, 80)
    assert (settings.retrieval_k, settings.retrieval_score_threshold) == (4, 0.33)
    assert (settings.embedding_timeout_seconds, settings.embedding_max_retries) == (5.0, 1)
    assert (settings.vector_db_timeout_seconds, settings.vector_table_name) == (3.0, "til_chunk")
    assert (settings.tutor.max_question_length, settings.tutor.max_model_calls) == (500, 4)
    assert settings.tutor.max_history_chars == 60_000
    assert settings.vector_db_username == "til_vector"


def test_til_db_defaults():
    settings = Settings(_env_file=None)

    assert (settings.til_db_host, settings.til_db_port, settings.til_db_name) == (
        "localhost",
        3306,
        "til_db",
    )
    assert settings.til_db_timeout_seconds == 3.0


def test_tutor_record_defaults():
    tutor = Settings(_env_file=None).tutor

    assert tutor.timezone == "Asia/Seoul"
    assert (tutor.recent_tils_max_days, tutor.recent_tils_limit) == (90, 50)


def test_default_timezone_is_checked_when_tutor_settings_are_made(monkeypatch):
    """시간대 자료가 없는 이미지에서는 첫 Tool 호출이 아니라 설정을 만들 때(기동 때) 멈춘다."""

    def missing(key: str) -> None:
        raise ZoneInfoNotFoundError(key)

    monkeypatch.setattr(config, "ZoneInfo", missing)

    with pytest.raises(ValidationError, match="Asia/Seoul"):
        TutorSettings()


def test_tutor_timezone_is_set_from_env(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("TUTOR__TIMEZONE=UTC\n", encoding="utf-8")

    assert Settings(_env_file=env_file).tutor.timezone == "UTC"


def test_env_overrides_default(monkeypatch):
    monkeypatch.setenv("CHUNK_SIZE", "800")

    assert Settings(_env_file=None).chunk_size == 800


def test_empty_env_value_keeps_default(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("VECTOR_DB_PORT=\nCHUNK_SIZE=\n", encoding="utf-8")

    settings = Settings(_env_file=env_file)

    assert (settings.vector_db_port, settings.chunk_size) == (5432, 600)


def test_agent_value_is_set_with_double_underscore_and_keeps_other_defaults(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("TUTOR__MAX_MODEL_CALLS=6\n", encoding="utf-8")

    tutor = Settings(_env_file=env_file).tutor

    assert (tutor.max_model_calls, tutor.max_question_length) == (6, 500)


def test_misspelled_agent_value_stops_startup(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("TUTOR__MAX_MODEL_CALL=6\n", encoding="utf-8")

    with pytest.raises(ValidationError, match="max_model_call"):
        Settings(_env_file=env_file)


@pytest.mark.parametrize(
    "values",
    [
        {"chunk_size": 100, "chunk_overlap": 100},
        {"chunk_size": 0},
        {"chunk_overlap": -1},
        {"retrieval_k": 0},
        {"retrieval_score_threshold": 1.5},
        {"embedding_timeout_seconds": 0},
        {"tutor": {"max_model_calls": 1}},
        {"til_db_timeout_seconds": 0},
        {"tutor": {"timezone": "Mars/Base"}},
        {"tutor": {"recent_tils_limit": 0}},
        {"tutor": {"recent_tils_max_days": 0}},
    ],
    ids=[
        "overlap-not-smaller",
        "zero-chunk",
        "negative-overlap",
        "zero-k",
        "score-over-one",
        "zero-timeout",
        "model-calls-without-search",
        "zero-til-db-timeout",
        "unknown-timezone",
        "zero-recent-limit",
        "zero-recent-days",
    ],
)
def test_rejects_values_that_cannot_work(values):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **values)
