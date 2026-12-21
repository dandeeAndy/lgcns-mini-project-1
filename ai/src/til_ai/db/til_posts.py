"""til_post·category 표에서 회원의 TIL 기록을 읽는 SQL, 결과 타입, 그 SQL을 부르는 객체를 둔다.

모든 조회는 기본값 없는 `member_id`로 거른다.
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import TextClause, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from til_ai.db.connection import readonly_account_problem
from til_ai.db_calls import db_call
from til_ai.errors import UNAVAILABLE_MESSAGE, ErrorCode, ServiceError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TilSummary:
    title: str
    category: str
    study_date: date


@dataclass(frozen=True)
class CategoryCount:
    category: str
    count: int


@dataclass(frozen=True)
class StudiedTils:
    """기간 안에 공부한 글.

    `items`는 최신순으로 잘린 목록이고, `total`과 `by_category`는 자르기 전 기간 전체의
    개수와 과목별 개수다.
    """

    items: list[TilSummary]
    total: int
    by_category: list[CategoryCount]


TILS_STUDIED_BETWEEN: TextClause = text(
    """
    SELECT p.title, c.name AS category, p.study_date,
           COUNT(*) OVER () AS total
    FROM til_post p
    JOIN category c ON c.category_id = p.category_id
    WHERE p.member_id = :member_id
      AND p.study_date BETWEEN :since AND :until
    ORDER BY p.study_date DESC, p.til_post_id DESC
    LIMIT :limit
    """
)

COUNT_TILS_BY_CATEGORY_BETWEEN: TextClause = text(
    """
    SELECT c.name AS category, COUNT(*) AS post_count
    FROM til_post p
    JOIN category c ON c.category_id = p.category_id
    WHERE p.member_id = :member_id
      AND p.study_date BETWEEN :since AND :until
    GROUP BY c.category_id, c.name, c.sort_order
    ORDER BY post_count DESC, c.sort_order, c.category_id
    """
)

COUNT_TILS_BY_CATEGORY: TextClause = text(
    """
    SELECT c.name AS category, COUNT(*) AS post_count
    FROM til_post p
    JOIN category c ON c.category_id = p.category_id
    WHERE p.member_id = :member_id
    GROUP BY c.category_id, c.name, c.sort_order
    ORDER BY post_count DESC, c.sort_order, c.category_id
    """
)


async def tils_studied_between(
    conn: AsyncConnection, *, member_id: int, since: date, until: date, limit: int
) -> StudiedTils:
    """`since`부터 `until`까지(둘 다 포함) 공부한 글을 최신순으로 `limit`개까지 읽는다.

    `total`과 `by_category`는 `limit`으로 자르기 전 기간 전체의 개수와 과목별 개수다.
    날짜는 부르는 쪽이 정해서 넘긴다. MariaDB의 `CURDATE()`는 서버 시간대를 따르기 때문이다.
    """
    _check_range(since, until, limit)
    period = {"member_id": member_id, "since": since, "until": until}
    rows = list(await conn.execute(TILS_STUDIED_BETWEEN, {**period, "limit": limit}))
    if not rows:
        return StudiedTils(items=[], total=0, by_category=[])
    counts = await conn.execute(COUNT_TILS_BY_CATEGORY_BETWEEN, period)
    items = [
        TilSummary(title=row.title, category=row.category, study_date=row.study_date)
        for row in rows
    ]
    return StudiedTils(
        items=items,
        total=rows[0].total,
        by_category=[CategoryCount(category=row.category, count=row.post_count) for row in counts],
    )


async def count_tils_by_category(conn: AsyncConnection, *, member_id: int) -> list[CategoryCount]:
    """과목별 글 개수를 많은 순으로 읽는다. 글이 없는 과목은 나오지 않는다."""
    result = await conn.execute(COUNT_TILS_BY_CATEGORY, {"member_id": member_id})
    return [CategoryCount(category=row.category, count=row.post_count) for row in result]


def _check_range(since: date, until: date, limit: int) -> None:
    # datetime은 date의 하위 클래스라 그대로 넘어오면 드라이버가 시각까지 붙여 보내고,
    # float limit은 MariaDB가 문법 오류로 거절한다.
    if isinstance(since, datetime) or isinstance(until, datetime):
        raise TypeError("since·until은 datetime이 아니라 date로 넘깁니다.")
    if type(limit) is not int or limit < 1:
        raise ValueError("limit은 1 이상의 정수여야 합니다.")
    if since > until:
        raise ValueError("since는 until보다 늦을 수 없습니다.")


@dataclass(frozen=True)
class TilPosts:
    """회원의 TIL 기록 조회.

    조회마다 연결을 빌려 쓰고 돌려주며, 연결부터 조회까지 시간 제한을 걸고
    실패는 `AI_UNAVAILABLE`로 바꾼다.
    """

    engine: AsyncEngine
    timeout_seconds: float

    async def studied_between(
        self, *, member_id: int, since: date, until: date, limit: int
    ) -> StudiedTils:
        _check_range(since, until, limit)
        async with self._connect(member_id) as conn:
            return await tils_studied_between(
                conn, member_id=member_id, since=since, until=until, limit=limit
            )

    async def count_by_category(self, *, member_id: int) -> list[CategoryCount]:
        async with self._connect(member_id) as conn:
            return await count_tils_by_category(conn, member_id=member_id)

    @asynccontextmanager
    async def _connect(self, member_id: int) -> AsyncIterator[AsyncConnection]:
        url = self.engine.url
        if problem := readonly_account_problem(url.username, url.password):
            logger.warning("til_db 조회를 하지 않습니다: %s (member_id=%s)", problem, member_id)
            raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE)
        async with db_call("til_db 조회", self.timeout_seconds, member_id=member_id):
            async with self.engine.connect() as conn:
                yield conn
