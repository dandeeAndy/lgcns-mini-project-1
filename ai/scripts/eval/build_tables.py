"""청크 크기별 평가용 조각 표를 만들고, 평가 질문이 검색하는 글을 모두 색인한다.

색인하는 글은 두 곳에서 읽는다.
- 시연 회원 A·B의 글: `scripts/sample_tils.json`. MariaDB에는 없고 평가용 조각 표에만 넣는다.
- 기록 회원과 다른 회원의 글: MariaDB. 기록 조회 Tool이 MariaDB를 읽으므로, 검색 Tool도 같은 글을
  같은 글 번호로 찾게 MariaDB에서 읽어 넣는다. 글이 `eval_tils.json`과 다르면 경고한다.

색인은 서비스와 같은 `index_post`로 하고, AI 서비스를 띄우지 않아도 된다.
이 표에 있지만 이번에 색인하지 않은 글의 조각은 지운다.

    uv run --env-file ../.env python scripts/eval/build_tables.py 600
    uv run --env-file ../.env python scripts/eval/build_tables.py 400 600 800 --tool-member 5
    uv run --env-file ../.env python scripts/eval/build_tables.py --drop 400 600 800
"""

import argparse
import asyncio
import json

from common import (
    EVAL_TILS_FILE,
    SAMPLE_FILE,
    add_member_options,
    chunk_counts,
    eval_settings,
    members_from,
    open_env,
)
from questions import OTHER, ROLE_NAMES, TOOL, Members
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from til_ai.config import Settings
from til_ai.indexing.schemas import IndexRequest
from til_ai.indexing.service import index_post
from til_ai.retrieval.vector_store import vector_db_url

DB_POSTS_SQL = text(
    "SELECT p.til_post_id, p.member_id, p.title, c.name, p.study_date, p.content"
    " FROM til_post p JOIN category c ON c.category_id = p.category_id"
    " WHERE p.member_id IN (:tool, :other) ORDER BY p.til_post_id"
)

COMPARED_FIELDS = ("category", "studyDate", "content")


async def load_db_posts(til_db: AsyncEngine, members: Members) -> list[dict]:
    """기록 회원과 다른 회원의 글을 색인 요청(`IndexRequest`)과 같은 모양으로 읽는다."""
    async with til_db.connect() as conn:
        rows = await conn.execute(DB_POSTS_SQL, {"tool": members.tool, "other": members.other})
        return [
            {
                "postId": post_id,
                "memberId": member_id,
                "title": title,
                "category": category,
                "studyDate": study_date.isoformat(),
                "content": content,
            }
            for post_id, member_id, title, category, study_date, content in rows
        ]


def differences(db_posts: list[dict], members: Members) -> list[str]:
    """MariaDB의 글이 `eval_tils.json`과 다른 점을 문장으로 돌려준다. 같으면 빈 목록이다."""
    expected = json.loads(EVAL_TILS_FILE.read_text(encoding="utf-8"))
    problems: list[str] = []
    for role in (TOOL, OTHER):
        member_id = members.id_of(role)
        who = f"{ROLE_NAMES[role]}({member_id})"
        want = {post["title"]: post for post in expected if post["role"] == role}
        mine = [post for post in db_posts if post["memberId"] == member_id]
        got = {post["title"]: post for post in mine}
        if len(got) < len(mine):
            problems.append(f"{who}에게 제목이 같은 글이 둘 이상 있습니다.")
        if missing := sorted(want.keys() - got.keys()):
            problems.append(f"{who}에게 없는 글: {', '.join(missing)}")
        if extra := sorted(got.keys() - want.keys()):
            problems.append(f"{who}에게 더 있는 글: {', '.join(extra)}")
        for title in sorted(want.keys() & got.keys()):
            if fields := [f for f in COMPARED_FIELDS if want[title][f] != got[title][f]]:
                problems.append(f"{who}의 「{title}」에서 다른 칸: {', '.join(fields)}")
    return problems


async def remove_other_posts(settings: Settings, keep: list[int]) -> int:
    """`keep`에 없는 글의 조각을 지우고, 지운 조각 수를 돌려준다.

    MariaDB에서 지운 글이나 회원 번호를 바꾸기 전에 넣은 글의 조각이 남으면 검색 결과가 달라진다.
    """
    engine = create_async_engine(vector_db_url(settings))
    try:
        async with engine.begin() as conn:
            result = await conn.execute(
                text(f"DELETE FROM {settings.vector_table_name} WHERE NOT (post_id = ANY(:keep))"),
                {"keep": keep},
            )
            return result.rowcount
    finally:
        await engine.dispose()


async def build(size: int, members: Members) -> bool:
    settings = eval_settings(chunk_size=size)
    async with open_env(settings) as env:
        try:
            db_posts = await load_db_posts(env.til_db, members)
        except SQLAlchemyError as exc:
            print(
                f"MariaDB에서 글을 읽지 못했습니다({type(exc).__name__}). MariaDB가 떠 있는지, "
                "루트 .env의 TIL_DB_READONLY_* 값과 그 계정의 SELECT 권한을 확인해 주세요."
            )
            return False
        if problems := differences(db_posts, members):
            print("경고: MariaDB의 평가용 글이 eval_tils.json과 다릅니다. 판정이 틀릴 수 있습니다.")
            for problem in problems:
                print(f"  - {problem}")
            print("  README의 '기록 회원과 다른 회원의 글 넣기'를 보고 글을 맞춰 주세요.")
        posts = json.loads(SAMPLE_FILE.read_text(encoding="utf-8")) + db_posts
        for post in posts:
            await index_post(IndexRequest.model_validate(post), table=env.table, settings=settings)
    removed = await remove_other_posts(settings, [post["postId"] for post in posts])
    counts = await chunk_counts(settings, "post_id") or {}
    titles = {post["postId"]: post["title"] for post in posts}
    print(
        f"{settings.vector_table_name}: 글 {len(posts)}개, 조각 {sum(counts.values())}개"
        + (f", 남아 있던 다른 글의 조각 {removed}개를 지움" if removed else "")
    )
    for post_id, count in sorted(counts.items()):
        print(f"  {post_id:>7} {titles.get(post_id, '?')}: 조각 {count}개")
    return True


async def drop(size: int) -> None:
    settings = eval_settings(chunk_size=size)
    engine = create_async_engine(vector_db_url(settings))
    try:
        async with engine.begin() as conn:
            await conn.execute(text(f"DROP TABLE IF EXISTS {settings.vector_table_name}"))
    finally:
        await engine.dispose()
    print(f"{settings.vector_table_name}: 지웠습니다")


async def main() -> int:
    parser = argparse.ArgumentParser(
        description="청크 크기별 평가용 조각 표를 만들거나(--drop이면) 지운다."
    )
    parser.add_argument(
        "sizes", nargs="+", type=int, help="청크 크기(글자 수). 여러 개를 줄 수 있다"
    )
    parser.add_argument("--drop", action="store_true", help="표를 만들지 않고 지운다")
    add_member_options(parser)
    args = parser.parse_args()
    members = members_from(parser, args)
    for size in args.sizes:
        if args.drop:
            await drop(size)
        elif not await build(size, members):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
