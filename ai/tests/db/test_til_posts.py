"""til_posts의 구조 규칙과 `TilPosts`의 오류 경로를 확인한다.

SQL 결과는 `test_til_posts_sql.py`가 본다.
"""

import asyncio
import inspect
import logging
import re
import time
from datetime import date, datetime
from typing import Any

import pytest
from sqlalchemy import TextClause, event

from til_ai.db import til_posts
from til_ai.db.connection import open_til_db
from til_ai.db.til_posts import TilPosts, tils_studied_between
from til_ai.errors import ErrorCode, ServiceError

SINCE, UNTIL = date(2026, 12, 11), date(2026, 12, 17)

QUERIES = {name: value for name, value in vars(til_posts).items() if isinstance(value, TextClause)}
"""이 모듈의 SQL 상수 전부. 새 SQL을 더하면 아래 검사가 저절로 그 SQL도 본다."""

READERS = [
    *(
        value
        for value in vars(til_posts).values()
        if inspect.iscoroutinefunction(value) and value.__module__ == til_posts.__name__
    ),
    *(
        method
        for name, method in inspect.getmembers(TilPosts, inspect.iscoroutinefunction)
        if not name.startswith("_")
    ),
]
"""회원의 기록을 읽는 함수와 메서드 전부."""


class RecordingConnection:
    """`execute`에 넘어온 SQL과 매개변수를 쌓는 가짜 연결. 쿼리를 불렀는지 보는 데만 쓴다."""

    def __init__(self) -> None:
        self.calls: list[tuple[TextClause, dict[str, Any]]] = []

    async def execute(self, statement: TextClause, params: dict[str, Any]) -> list[Any]:
        self.calls.append((statement, params))
        return []


def warnings_from_til_posts(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [record.getMessage() for record in caplog.records if record.name == til_posts.__name__]


@pytest.mark.parametrize("name", sorted(QUERIES))
def test_every_query_binds_member_id(name):
    statement = QUERIES[name]

    assert "p.member_id = :member_id" in statement.text
    assert "member_id" in statement.compile().params


@pytest.mark.parametrize("name", sorted(QUERIES))
def test_queries_touch_only_tables_granted_to_reader(name):
    sql = QUERIES[name].text

    assert set(re.findall(r"\b(?:FROM|JOIN)\s+(\w+)", sql)) == {"til_post", "category"}
    assert not re.search(r"\bFROM\s+\w+(?:\s+\w+)?\s*,", sql), "쉼표 조인은 쓰지 않는다"


@pytest.mark.parametrize("reader", READERS, ids=lambda reader: reader.__qualname__)
def test_every_reader_needs_member_id_by_name(reader):
    member_id = inspect.signature(reader).parameters["member_id"]

    assert member_id.kind is inspect.Parameter.KEYWORD_ONLY
    assert member_id.default is inspect.Parameter.empty


@pytest.mark.parametrize(
    ("since", "until", "limit", "error"),
    [
        (SINCE, UNTIL, 0, ValueError),
        (UNTIL, SINCE, 10, ValueError),
        (SINCE, UNTIL, 5.0, ValueError),
        (SINCE, UNTIL, True, ValueError),
        (datetime(2026, 12, 11, 9), UNTIL, 10, TypeError),
    ],
    ids=["zero-limit", "reversed-range", "float-limit", "bool-limit", "datetime-since"],
)
def test_studied_between_refuses_bad_arguments_without_querying(since, until, limit, error):
    conn = RecordingConnection()

    with pytest.raises(error):
        asyncio.run(tils_studied_between(conn, member_id=7, since=since, until=until, limit=limit))

    assert conn.calls == []


def test_til_posts_checks_range_before_connecting(readonly_settings):
    settings = readonly_settings(til_db_host="127.0.0.1", til_db_port=1)

    async def ask_with_zero_limit() -> None:
        async with open_til_db(settings) as engine:
            posts = TilPosts(engine=engine, timeout_seconds=1.0)
            await posts.studied_between(member_id=7, since=SINCE, until=UNTIL, limit=0)

    with pytest.raises(ValueError):
        asyncio.run(ask_with_zero_limit())


def test_til_posts_gives_up_when_server_never_answers(readonly_settings):
    async def ask_silent_server() -> float:
        writers: list[asyncio.StreamWriter] = []
        server = await asyncio.start_server(
            lambda reader, writer: writers.append(writer), "127.0.0.1", 0
        )
        port = server.sockets[0].getsockname()[1]
        settings = readonly_settings(til_db_host="127.0.0.1", til_db_port=port)
        start = time.monotonic()
        try:
            async with open_til_db(settings) as engine:
                posts = TilPosts(engine=engine, timeout_seconds=0.2)
                with pytest.raises(ServiceError) as caught:
                    await posts.count_by_category(member_id=7)
                assert caught.value.code is ErrorCode.AI_UNAVAILABLE
            return time.monotonic() - start
        finally:
            for writer in writers:
                writer.close()
            server.close()

    # 시간 제한이 빠지면 영원히 기다리므로, 바깥에서 한 번 더 끊어 실패로 드러낸다.
    assert asyncio.run(asyncio.wait_for(ask_silent_server(), 5)) < 1.0


def test_til_posts_turns_unreachable_db_into_unavailable(readonly_settings, caplog):
    settings = readonly_settings(til_db_host="127.0.0.1", til_db_port=1)

    async def ask_unreachable_db() -> None:
        async with open_til_db(settings) as engine:
            await TilPosts(engine=engine, timeout_seconds=1.0).count_by_category(member_id=7)

    with caplog.at_level(logging.WARNING), pytest.raises(ServiceError) as caught:
        asyncio.run(ask_unreachable_db())

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert "til_db 조회 실패: OperationalError" in caplog.text
    assert "p@ss" not in caplog.text


@pytest.mark.parametrize(
    "account",
    [
        {"til_db_readonly_username": ""},
        {"til_db_readonly_password": ""},
        {"til_db_readonly_password": "비밀번호"},
    ],
    ids=["no-username", "no-password", "non-ascii-password"],
)
def test_til_posts_refuses_unusable_account_without_connecting(readonly_settings, caplog, account):
    attempts: list[str] = []

    async def ask_without_account() -> None:
        async with open_til_db(readonly_settings(**account)) as engine:
            event.listen(engine.sync_engine, "do_connect", lambda *args: attempts.append("try"))
            await TilPosts(engine=engine, timeout_seconds=1.0).count_by_category(member_id=7)

    with caplog.at_level(logging.WARNING), pytest.raises(ServiceError) as caught:
        asyncio.run(ask_without_account())

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert attempts == []
    [warning] = warnings_from_til_posts(caplog)
    assert "TIL_DB_READONLY" in warning
    assert "member_id=7" in warning
