"""til_posts의 SQL을 실제로 돌려 회원 거르기, 날짜 경계, 순서, 개수를 확인한다.

sqlite3 메모리 DB로는 늘 돌고, `.env`의 MariaDB에 붙으면 같은 검사를 MariaDB에서도 돌린다.
MariaDB에서는 쓰기 계정(Spring용)으로 붙어 그 연결에서만 보이는 임시 테이블을 만들므로,
같은 이름의 진짜 테이블은 가려지고 개발 중인 데이터는 바뀌지 않는다.
읽기 전용 계정이 진짜 표를 읽을 수 있는지는 마지막 테스트가 따로 본다.
"""

import asyncio
import sqlite3
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import date
from typing import Any

import pytest
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL, Connection, create_engine, make_url, text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.ext.asyncio import create_async_engine

from til_ai.config import REPO_ROOT, Settings
from til_ai.db.connection import open_til_db, readonly_account_problem, til_db_url
from til_ai.db.til_posts import (
    COUNT_TILS_BY_CATEGORY_BETWEEN,
    CategoryCount,
    StudiedTils,
    TilPosts,
    TilSummary,
    count_tils_by_category,
    tils_studied_between,
)

ME, OTHER, EMPTY = 7, 8, 9
SINCE, UNTIL = date(2026, 12, 11), date(2026, 12, 17)

# 이름순, sort_order순, category_id순이 모두 다르다. DB와 Java는 개수가 같아 sort_order로 갈린다.
CATEGORIES = [(1, "DB", 3), (2, "Java", 1), (3, "Spring", 2)]
POSTS = [
    # (til_post_id, member_id, category_id, title, study_date)
    (1, ME, 2, "범위 하루 전", date(2026, 12, 10)),
    (2, ME, 3, "범위 첫날", SINCE),
    (3, ME, 3, "가운데 A", date(2026, 12, 14)),
    (4, ME, 1, "가운데 B", date(2026, 12, 14)),
    (5, ME, 3, "범위 끝날", UNTIL),
    (6, ME, 2, "범위 하루 뒤", date(2026, 12, 18)),
    (7, OTHER, 2, "남의 글", date(2026, 12, 14)),
    (8, OTHER, 2, "남의 글 둘", date(2026, 12, 15)),
    (9, OTHER, 2, "남의 글 셋", date(2026, 12, 16)),
    (10, ME, 1, "나중에 쓴 옛 공부", date(2026, 12, 12)),  # 번호는 크지만 날짜는 이르다
]

SQLITE_TABLES = [
    "CREATE TABLE category (category_id INTEGER PRIMARY KEY, name TEXT NOT NULL,"
    " sort_order INTEGER NOT NULL)",
    "CREATE TABLE til_post (til_post_id INTEGER PRIMARY KEY, member_id INTEGER NOT NULL,"
    " category_id INTEGER NOT NULL, title TEXT NOT NULL, study_date DATE NOT NULL)",
]
MARIADB_TABLES = [
    "CREATE TEMPORARY TABLE category (category_id BIGINT PRIMARY KEY,"
    " name VARCHAR(30) NOT NULL, sort_order INT NOT NULL) DEFAULT CHARSET=utf8mb4",
    "CREATE TEMPORARY TABLE til_post (til_post_id BIGINT PRIMARY KEY,"
    " member_id BIGINT NOT NULL, category_id BIGINT NOT NULL,"
    " title VARCHAR(100) NOT NULL, study_date DATE NOT NULL,"
    " INDEX (member_id, study_date)) DEFAULT CHARSET=utf8mb4",
]

Query = Callable[[Any], Awaitable[Any]]
RunQuery = Callable[[Query], Any]


class WriterAccount(BaseSettings):
    """테스트만 쓰는 MariaDB 쓰기 계정(Spring용). AI 서비스의 `Settings`에는 넣지 않는다."""

    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env", extra="ignore", env_ignore_empty=True
    )

    til_db_username: str = ""
    til_db_password: SecretStr = SecretStr("")


class OneConnectionEngine:
    """`TilPosts`가 빌려 쓸 연결 하나를 내주는 엔진 흉내.

    계정 검사를 지나도록 주소에 계정을 둔다.
    """

    url = make_url("mysql+aiomysql://reader:pw@db/til_db")

    def __init__(self, conn: Any) -> None:
        self.conn = conn

    @asynccontextmanager
    async def connect(self) -> AsyncIterator[Any]:
        yield self.conn


def _insert_rows(execute: Callable[..., Any]) -> None:
    execute(
        text("INSERT INTO category VALUES (:id, :name, :sort)"),
        [{"id": i, "name": n, "sort": s} for i, n, s in CATEGORIES],
    )
    execute(
        text("INSERT INTO til_post VALUES (:id, :member, :cat, :title, :day)"),
        [{"id": i, "member": m, "cat": c, "title": t, "day": d} for i, m, c, t, d in POSTS],
    )


class SyncConnectionFacade:
    """sqlite의 동기 연결을 `AsyncConnection.execute`처럼 await하게 감싼다."""

    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    async def execute(self, statement: Any, params: dict[str, Any]) -> Any:
        return self.conn.execute(statement, params)


def _sqlite_runner(monkeypatch: pytest.MonkeyPatch) -> RunQuery:
    # date를 ISO 문자열로 넣고 DATE 열을 date로 읽는다. 전역 등록이라 테스트가 끝나면 되돌린다.
    monkeypatch.setitem(sqlite3.adapters, (date, sqlite3.PrepareProtocol), date.isoformat)
    monkeypatch.setitem(sqlite3.converters, "DATE", lambda raw: date.fromisoformat(raw.decode()))

    def run(query: Query) -> Any:
        engine = create_engine("sqlite://", connect_args={"detect_types": sqlite3.PARSE_DECLTYPES})
        with engine.begin() as conn:
            for ddl in SQLITE_TABLES:
                conn.execute(text(ddl))
            _insert_rows(conn.execute)
            return asyncio.run(query(SyncConnectionFacade(conn)))

    return run


def _skip_unless_reachable(url: URL) -> None:
    async def probe() -> None:
        engine = create_async_engine(url, connect_args={"connect_timeout": 2})
        try:
            async with asyncio.timeout(5), engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
        finally:
            await engine.dispose()

    try:
        asyncio.run(probe())
    except (SQLAlchemyError, OSError, TimeoutError) as exc:
        # 오류 문구에는 계정 이름과 호스트가 들어가므로, 건너뛰는 이유에는 오류 번호만 적는다.
        cause = exc.orig if isinstance(exc, DBAPIError) else exc
        code = cause.args[0] if cause.args and isinstance(cause.args[0], int) else ""
        pytest.skip(
            "MariaDB에 붙지 못해 건너뜁니다(TIL_DB_PORT가 다른 서버를 가리키는지 확인): "
            f"{type(cause).__name__} {code}"
        )


@pytest.fixture(scope="module")
def mariadb_writer_url() -> URL:
    """MariaDB에 한 번만 붙어 본다.

    건너뛰면 이 모듈의 쓰기 계정 테스트가 모두 같은 이유로 건너뛴다.
    """
    account = WriterAccount()
    password = account.til_db_password.get_secret_value()
    if not (account.til_db_username and password):
        pytest.skip("MariaDB 쓰기 계정(TIL_DB_USERNAME·TIL_DB_PASSWORD)이 없어 건너뜁니다")
    settings = Settings()
    url = URL.create(
        "mysql+aiomysql",
        username=account.til_db_username,
        password=password,
        host=settings.til_db_host,
        port=settings.til_db_port,
        database=settings.til_db_name,
        query={"charset": "utf8mb4"},
    )
    _skip_unless_reachable(url)
    return url


def _mariadb_runner(url: URL) -> RunQuery:
    def run(query: Query) -> Any:
        async def scenario() -> Any:
            engine = create_async_engine(url)
            try:
                async with asyncio.timeout(10), engine.connect() as conn:
                    for ddl in MARIADB_TABLES:
                        await conn.execute(text(ddl))
                    await conn.run_sync(lambda sync_conn: _insert_rows(sync_conn.execute))
                    return await query(conn)
            finally:
                await engine.dispose()

        return asyncio.run(scenario())

    return run


@pytest.fixture(params=["sqlite", pytest.param("mariadb", marks=pytest.mark.mariadb)])
def run_query(request, monkeypatch) -> RunQuery:
    if request.param == "sqlite":
        return _sqlite_runner(monkeypatch)
    return _mariadb_runner(request.getfixturevalue("mariadb_writer_url"))


def test_studied_between_keeps_both_ends_newest_first_and_only_mine(run_query):
    found = run_query(
        lambda conn: tils_studied_between(conn, member_id=ME, since=SINCE, until=UNTIL, limit=10)
    )

    assert found == StudiedTils(
        items=[
            TilSummary("범위 끝날", "Spring", UNTIL),
            TilSummary("가운데 B", "DB", date(2026, 12, 14)),
            TilSummary("가운데 A", "Spring", date(2026, 12, 14)),
            TilSummary("나중에 쓴 옛 공부", "DB", date(2026, 12, 12)),
            TilSummary("범위 첫날", "Spring", SINCE),
        ],
        total=5,
        by_category=[CategoryCount("Spring", 3), CategoryCount("DB", 2)],
    )


def test_studied_between_cuts_at_limit_but_counts_all(run_query):
    found = run_query(
        lambda conn: tils_studied_between(conn, member_id=ME, since=SINCE, until=UNTIL, limit=2)
    )

    assert ([item.title for item in found.items], found.total) == (["범위 끝날", "가운데 B"], 5)
    assert found.by_category == [CategoryCount("Spring", 3), CategoryCount("DB", 2)]


def test_studied_between_reads_a_single_day(run_query):
    found = run_query(
        lambda conn: tils_studied_between(conn, member_id=ME, since=SINCE, until=SINCE, limit=10)
    )

    assert ([item.title for item in found.items], found.total) == (["범위 첫날"], 1)
    assert found.by_category == [CategoryCount("Spring", 1)]


def test_studied_between_orders_tied_categories_by_sort_order(run_query):
    day = date(2026, 12, 14)

    found = run_query(
        lambda conn: tils_studied_between(conn, member_id=ME, since=day, until=day, limit=10)
    )

    assert found.by_category == [CategoryCount("Spring", 1), CategoryCount("DB", 1)]


def test_count_by_category_counts_only_mine_most_first_then_sort_order(run_query):
    counts = run_query(lambda conn: count_tils_by_category(conn, member_id=ME))

    assert counts == [
        CategoryCount("Spring", 3),
        CategoryCount("Java", 2),
        CategoryCount("DB", 2),
    ]


def test_member_without_posts_gets_nothing(run_query):
    found = run_query(
        lambda conn: tils_studied_between(conn, member_id=EMPTY, since=SINCE, until=UNTIL, limit=10)
    )
    counts = run_query(lambda conn: count_tils_by_category(conn, member_id=EMPTY))

    assert (found, counts) == (StudiedTils(items=[], total=0, by_category=[]), [])


def test_til_posts_passes_range_and_limit_to_the_query(run_query):
    found = run_query(
        lambda conn: TilPosts(engine=OneConnectionEngine(conn), timeout_seconds=5).studied_between(
            member_id=ME, since=date(2026, 12, 12), until=UNTIL, limit=2
        )
    )

    assert ([item.title for item in found.items], found.total) == (["범위 끝날", "가운데 B"], 4)
    assert found.by_category == [CategoryCount("Spring", 2), CategoryCount("DB", 2)]


def test_til_posts_counts_only_the_asking_member(run_query):
    counts = run_query(
        lambda conn: TilPosts(
            engine=OneConnectionEngine(conn), timeout_seconds=5
        ).count_by_category(member_id=OTHER)
    )

    assert counts == [CategoryCount("Java", 3)]


@pytest.fixture(scope="module")
def readonly_settings_from_env() -> Settings:
    settings = Settings()
    url = til_db_url(settings)
    if problem := readonly_account_problem(url.username, url.password):
        pytest.skip(f"읽기 전용 계정을 쓸 수 없어 건너뜁니다: {problem}")
    _skip_unless_reachable(url)
    return settings


@pytest.mark.mariadb
def test_queries_run_on_real_tables_with_readonly_account(readonly_settings_from_env):
    """진짜 표와 읽기 전용 계정으로 SQL을 돌린다. 없는 회원(-1)을 읽으므로 데이터는 바뀌지 않는다.

    컬럼 이름이 바뀌었거나(1054) 권한이 없으면(1142) 여기서 실패한다.
    `TilPosts`를 거치면 오류 원인이 `AI_UNAVAILABLE`로 가려지므로 함수를 바로 부른다.
    """

    async def ask() -> tuple[StudiedTils, list[CategoryCount], list[Any]]:
        async with open_til_db(readonly_settings_from_env) as engine, engine.connect() as conn:
            found = await tils_studied_between(
                conn, member_id=-1, since=SINCE, until=UNTIL, limit=1
            )
            # 글이 없으면 tils_studied_between이 과목별 개수 SQL을 건너뛰므로 따로 돌린다.
            period = await conn.execute(
                COUNT_TILS_BY_CATEGORY_BETWEEN, {"member_id": -1, "since": SINCE, "until": UNTIL}
            )
            return found, await count_tils_by_category(conn, member_id=-1), list(period)

    assert asyncio.run(ask()) == (StudiedTils(items=[], total=0, by_category=[]), [], [])
