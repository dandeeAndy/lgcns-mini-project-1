"""Spring이 쓰는 MariaDB(til_db)에 읽기 전용 계정으로 붙는 연결 풀을 연다."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from til_ai.config import Settings

logger = logging.getLogger(__name__)


def readonly_account_problem(username: str | None, password: str | None) -> str | None:
    """읽기 전용 계정으로 로그인할 수 없는 이유를 돌려준다. 쓸 수 있으면 None이다.

    계정 이름이 비면 드라이버가 OS 사용자 이름으로 로그인을 시도하고,
    aiomysql은 비밀번호를 latin1로 보내므로 ASCII가 아닌 글자가 있으면 로그인하지 못한다.
    """
    if not (username and password):
        return "TIL_DB_READONLY_USERNAME·TIL_DB_READONLY_PASSWORD가 비어 있습니다"
    if not password.isascii():
        return "TIL_DB_READONLY_PASSWORD에 영문·숫자·기호가 아닌 글자가 있습니다"
    return None


def til_db_url(settings: Settings) -> URL:
    """읽기 전용 계정의 접속 주소를 만든다.

    한글 제목이 깨지지 않게 드라이버 기본값에 기대지 않고 연결 문자셋을 utf8mb4로 정한다.
    """
    return URL.create(
        "mysql+aiomysql",
        username=settings.til_db_readonly_username,
        password=settings.til_db_readonly_password.get_secret_value(),
        host=settings.til_db_host,
        port=settings.til_db_port,
        database=settings.til_db_name,
        query={"charset": "utf8mb4"},
    )


@asynccontextmanager
async def open_til_db(settings: Settings) -> AsyncIterator[AsyncEngine]:
    """읽기 전용 연결 풀을 만든다. 블록을 빠져나가면 연결 풀을 닫는다.

    엔진은 첫 조회 때 MariaDB에 붙는다. MariaDB는 오래 쉰 연결을 끊으므로 꺼내 쓰기 전에 확인한다.
    조회는 모두 SELECT 문장 하나라서 자동 커밋으로 두고,
    연결을 돌려줄 때 ROLLBACK 왕복을 하지 않는다.
    `connect_timeout`은 TCP 연결을 여는 데에만 걸리므로,
    조회 전체의 시간 제한은 이 엔진을 쓰는 쪽이 건다.
    읽기 전용 계정을 쓸 수 없어도 기동은 막지 않고 경고만 남긴다.
    """
    url = til_db_url(settings)
    if problem := readonly_account_problem(url.username, url.password):
        logger.warning(
            "%s. 기록 조회 Tool이 동작하지 않습니다. 루트 .env를 확인해 주세요.", problem
        )
    engine = create_async_engine(
        url,
        isolation_level="AUTOCOMMIT",
        skip_autocommit_rollback=True,
        pool_pre_ping=True,
        pool_timeout=settings.til_db_timeout_seconds,
        connect_args={"connect_timeout": settings.til_db_timeout_seconds},
    )
    try:
        yield engine
    finally:
        await engine.dispose()
