"""평가 스크립트가 함께 쓰는 부품: 파일 위치, 평가용 설정, 회원 옵션, 조각 표 확인, 튜터 그래프."""

import argparse
from collections.abc import AsyncIterator, Iterable
from contextlib import AsyncExitStack, asynccontextmanager
from dataclasses import dataclass
from pathlib import Path

from langchain_core.embeddings import Embeddings
from questions import ROLE_NAMES, Members
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from til_ai.agentkit.chat_model import build_chat_model, close_chat_model
from til_ai.agents.tutor.agent import TutorGraph, build_graph
from til_ai.agents.tutor.resources import TutorResources
from til_ai.config import Settings
from til_ai.db.connection import open_til_db
from til_ai.db.til_posts import TilPosts
from til_ai.retrieval.embeddings import build_embeddings, close_embeddings
from til_ai.retrieval.vector_store import ChunkTable, open_chunk_table, vector_db_url

EVAL_DIR = Path(__file__).resolve().parent
SAMPLE_FILE = Path(__file__).resolve().parents[1] / "sample_tils.json"
EVAL_TILS_FILE = EVAL_DIR / "eval_tils.json"
RESULTS_DIR = EVAL_DIR / "results"


def table_name(chunk_size: int) -> str:
    """청크 크기마다 따로 두는 평가용 조각 표의 이름. 서비스가 쓰는 조각 표와 겹치지 않는다."""
    return f"til_chunk_eval_c{chunk_size}"


def eval_settings(
    chunk_size: int | None = None, k: int | None = None, threshold: float | None = None
) -> Settings:
    """평가에 쓸 설정을 만든다. 넘기지 않은 값은 실행하는 코드의 기본값과 환경 변수를 따른다.

    조각 표는 청크 크기에 맞는 평가용 표로 바꾼다.
    """
    given = {"chunk_size": chunk_size, "retrieval_k": k, "retrieval_score_threshold": threshold}
    settings = Settings(**{key: value for key, value in given.items() if value is not None})
    return settings.model_copy(update={"vector_table_name": table_name(settings.chunk_size)})


def describe(settings: Settings) -> str:
    return (
        f"청크 {settings.chunk_size}자 · k {settings.retrieval_k} · "
        f"점수 기준 {settings.retrieval_score_threshold} · 조각 표 {settings.vector_table_name}"
    )


def add_member_options(parser: argparse.ArgumentParser) -> None:
    """기록 회원과 다른 회원의 번호 옵션을 단다.

    회원 번호는 Spring이 정하므로 PC마다 다를 수 있다.
    """
    parser.add_argument(
        "--tool-member",
        type=int,
        default=2,
        help="eval_tils.json에서 role이 tool인 글을 가진 회원 번호 (기본 2)",
    )
    parser.add_argument(
        "--other-member",
        type=int,
        default=3,
        help="eval_tils.json에서 role이 other인 글을 가진 회원 번호 (기본 3)",
    )


def members_from(parser: argparse.ArgumentParser, args: argparse.Namespace) -> Members:
    members = Members(tool=args.tool_member, other=args.other_member)
    if members.tool == members.other:
        parser.error("--tool-member와 --other-member는 서로 다른 회원이어야 합니다.")
    return members


async def chunk_counts(settings: Settings, column: str) -> dict[int, int] | None:
    """평가용 조각 표의 조각 수를 `column`(`member_id`나 `post_id`)별로 센다.

    표가 없으면 None을 돌려준다.
    """
    engine = create_async_engine(vector_db_url(settings))
    try:
        async with engine.connect() as conn:
            exists = await conn.scalar(
                text("SELECT to_regclass(CAST(:table AS text)) IS NOT NULL"),
                {"table": settings.vector_table_name},
            )
            if not exists:
                return None
            rows = await conn.execute(
                text(
                    f"SELECT {column}, count(*) FROM {settings.vector_table_name} GROUP BY {column}"
                )
            )
            return {key: count for key, count in rows.all()}
    finally:
        await engine.dispose()


async def table_ready(settings: Settings, roles: Iterable[str], members: Members) -> bool:
    """평가용 조각 표가 있는지 확인한다. 표가 없으면 False, 조각이 없는 회원은 경고만 한다.

    조각 표를 여는 쪽(`open_chunk_table`)은 표가 없으면 빈 표를 만든다. 빈 표로 물으면 모든 검색이
    "기록 없음"이 되어 결과가 조용히 틀리므로, 열기 전에 먼저 확인한다.
    """
    counts = await chunk_counts(settings, "member_id")
    size = settings.chunk_size
    if not counts:
        print(
            f"{settings.vector_table_name}이 없거나 비어 있습니다. "
            f"먼저 build_tables.py {size}로 만들어 주세요."
        )
        return False
    empty = [
        f"{ROLE_NAMES[role]}({members.id_of(role)})"
        for role in sorted(set(roles))
        if not counts.get(members.id_of(role))
    ]
    if empty:
        print(
            f"경고: {settings.vector_table_name}에 조각이 없는 회원: {', '.join(empty)}. "
            f"회원 번호 옵션이 build_tables.py {size}를 돌릴 때와 같은지 확인해 주세요."
        )
    return True


@dataclass
class Env:
    settings: Settings
    embeddings: Embeddings
    table: ChunkTable
    til_db: AsyncEngine
    graph: TutorGraph


@asynccontextmanager
async def open_env(settings: Settings) -> AsyncIterator[Env]:
    """서버 기동(`lifespan`)과 같은 부품으로 튜터 그래프를 만든다.

    블록을 빠져나가면 연결을 모두 닫는다.
    """
    async with AsyncExitStack() as stack:
        chat_model = build_chat_model(settings)
        stack.push_async_callback(close_chat_model, chat_model)
        embeddings = build_embeddings(settings)
        stack.push_async_callback(close_embeddings, embeddings)
        table = await stack.enter_async_context(open_chunk_table(settings, embeddings))
        til_db = await stack.enter_async_context(open_til_db(settings))
        resources = TutorResources(
            chunk_table=table,
            til_posts=TilPosts(engine=til_db, timeout_seconds=settings.til_db_timeout_seconds),
        )
        graph = build_graph(chat_model, resources, settings)
        yield Env(settings, embeddings, table, til_db, graph)
