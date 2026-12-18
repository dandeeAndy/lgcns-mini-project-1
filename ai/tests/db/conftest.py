from collections.abc import Callable

import pytest

from til_ai.config import Settings


@pytest.fixture
def readonly_settings() -> Callable[..., Settings]:
    """`.env` 없이 읽기 전용 계정 값을 채운 설정을 만든다. 키워드로 받은 값이 기본값을 덮는다."""

    def make(**overrides: object) -> Settings:
        values: dict[str, object] = {
            "til_db_host": "mariadb",
            "til_db_port": 3307,
            "til_db_name": "til_db",
            "til_db_readonly_username": "til_reader",
            "til_db_readonly_password": "p@ss:w/rd",
        }
        return Settings(_env_file=None, **(values | overrides))

    return make
