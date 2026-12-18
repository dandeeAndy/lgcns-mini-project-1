"""PGvector의 조각 표를 열고, 그 표를 읽고 쓸 때 함께 지킬 이름과 규칙을 둔다."""

import asyncio
import logging
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date
from typing import Any, TypedDict

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_postgres import Column, PGEngine, PGVectorStore
from langchain_postgres.v2.indexes import DistanceStrategy
from sqlalchemy import URL, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from til_ai.config import Settings
from til_ai.errors import UNAVAILABLE_MESSAGE, ErrorCode, ServiceError

logger = logging.getLogger(__name__)


class ChunkMetadata(TypedDict):
    """조각마다 저장하는 메타데이터. `FILTER_COLUMNS`의 키는 컬럼에, 나머지는 JSON 열에 들어간다."""

    member_id: int
    post_id: int
    title: str
    study_date: str
    category: str


FILTER_COLUMNS = ("member_id", "post_id")
"""검색과 삭제에서 거르는 키. 표를 만들 때와 저장소를 열 때 같은 목록을 넘긴다."""

EMBEDDING_COLUMN = "embedding"

DISTANCE_STRATEGY = DistanceStrategy.COSINE_DISTANCE
"""검색이 돌려주는 거리의 종류. `ChunkTable.search`의 점수(1 − 거리)는 코사인 거리에서만 맞다."""


def post_filter(post_id: int) -> dict[str, Any]:
    return {"post_id": {"$eq": post_id}}


def member_filter(member_id: int) -> dict[str, Any]:
    return {"member_id": {"$eq": member_id}}


def study_date_filter(since: date, until: date) -> dict[str, Any]:
    """공부한 날이 `since`부터 `until`까지(둘 다 포함)인 조각만 남기는 필터.

    `study_date`는 JSON 메타데이터에 ISO 문자열로 있다. 날짜 값을 넘기면
    langchain_postgres가 DATE로 바꿔 비교한다.
    """
    if since > until:
        raise ValueError("since는 until보다 늦을 수 없습니다.")
    return {"study_date": {"$between": [since, until]}}


@dataclass(frozen=True)
class ChunkTable:
    """TIL 조각 표 하나. 조각을 넣고 지우는 일과 검색이 모두 `vector_store`를 거친다."""

    vector_store: PGVectorStore
    timeout_seconds: float

    @property
    def embeddings(self) -> Embeddings:
        """조각을 넣을 때와 찾을 때 같은 임베딩을 쓰도록 저장소의 임베딩을 꺼낸다."""
        return self.vector_store.embeddings

    async def replace_post(
        self, post_id: int, chunks: Sequence[Document], vectors: Sequence[list[float]]
    ) -> None:
        """글의 예전 조각을 지우고 새 조각을 넣는다.

        지우기와 넣기는 따로 커밋한다. 넣기 도중 실패하면 그 글의 조각이 일부만 남고,
        같은 요청을 다시 보내면 바로잡힌다.
        """
        async with vector_db_call(self.timeout_seconds, post_id=post_id):
            await self.vector_store.adelete(filter=post_filter(post_id))
        async with vector_db_call(self.timeout_seconds, post_id=post_id):
            await self.vector_store.aadd_embeddings(
                [chunk.page_content for chunk in chunks],
                list(vectors),
                metadatas=[chunk.metadata for chunk in chunks],
            )

    async def delete_post(self, post_id: int) -> None:
        async with vector_db_call(self.timeout_seconds, post_id=post_id):
            await self.vector_store.adelete(filter=post_filter(post_id))

    async def search(
        self,
        vector: Sequence[float],
        *,
        member_id: int,
        k: int,
        studied_between: tuple[date, date] | None = None,
    ) -> list[tuple[Document, float]]:
        """회원 한 명의 조각 가운데 `vector`와 가까운 k개를 (조각, 관련도 점수)로 돌려준다.

        점수는 1 − 거리(`DISTANCE_STRATEGY`)라서 1에 가까울수록 관련이 크다.
        `studied_between`을 주면 공부한 날이 그 기간인 조각에서만 찾는다.
        """
        filter = member_filter(member_id)
        if studied_between is not None:
            filter = {"$and": [filter, study_date_filter(*studied_between)]}
        async with vector_db_call(self.timeout_seconds, member_id=member_id):
            found = await self.vector_store.asimilarity_search_with_score_by_vector(
                list(vector), k=k, filter=filter
            )
        return [(chunk, 1.0 - distance) for chunk, distance in found]


def vector_db_url(settings: Settings) -> URL:
    return URL.create(
        "postgresql+psycopg",
        username=settings.vector_db_username,
        password=settings.vector_db_password.get_secret_value(),
        host=settings.vector_db_host,
        port=settings.vector_db_port,
        database=settings.vector_db_name,
    )


@asynccontextmanager
async def open_chunk_table(settings: Settings, embeddings: Embeddings) -> AsyncIterator[ChunkTable]:
    """조각 표가 없으면 만들고 연다. 블록을 빠져나가면 연결 풀을 닫는다."""
    engine = create_async_engine(vector_db_url(settings), pool_pre_ping=True)
    try:
        pg_engine = PGEngine.from_engine(engine)
        try:
            async with asyncio.timeout(settings.vector_db_timeout_seconds):
                await _prepare_table(engine, pg_engine, settings)
                vector_store = await PGVectorStore.create(
                    pg_engine,
                    embedding_service=embeddings,
                    table_name=settings.vector_table_name,
                    embedding_column=EMBEDDING_COLUMN,
                    metadata_columns=list(FILTER_COLUMNS),
                    distance_strategy=DISTANCE_STRATEGY,
                )
        except (SQLAlchemyError, OSError) as exc:
            raise RuntimeError(
                "PGvector에 연결하지 못했습니다. PGvector가 떠 있는지"
                "(docker compose up -d pgvector), "
                "루트 .env의 VECTOR_DB_* 값이 맞는지 확인해 주세요."
            ) from exc
        yield ChunkTable(
            vector_store=vector_store, timeout_seconds=settings.vector_db_timeout_seconds
        )
    finally:
        await engine.dispose()


async def _prepare_table(engine: AsyncEngine, pg_engine: PGEngine, settings: Settings) -> None:
    """표가 없으면 만들고, 있으면 벡터 차원이 설정과 같은지 확인한다."""
    async with engine.connect() as conn:
        vector_type = await conn.scalar(
            text(
                "SELECT format_type(a.atttypid, a.atttypmod) FROM pg_attribute a"
                " WHERE a.attrelid = to_regclass(format('%I.%I', 'public', CAST(:table AS text)))"
                " AND a.attname = :column"
            ),
            {"table": settings.vector_table_name, "column": EMBEDDING_COLUMN},
        )
    expected = f"vector({settings.embedding_dimensions})"
    if vector_type is None:
        await pg_engine.ainit_vectorstore_table(
            table_name=settings.vector_table_name,
            vector_size=settings.embedding_dimensions,
            embedding_column=EMBEDDING_COLUMN,
            metadata_columns=[Column(name, "BIGINT", nullable=False) for name in FILTER_COLUMNS],
        )
    elif vector_type != expected:
        raise RuntimeError(
            f"조각 표 {settings.vector_table_name}의 벡터 열은 {vector_type}인데 "
            f"EMBEDDING_DIMENSIONS는 {settings.embedding_dimensions}입니다. "
            "표를 지우고 모든 글을 다시 색인해야 합니다."
        )


@asynccontextmanager
async def vector_db_call(timeout_seconds: float, **ids: int) -> AsyncIterator[None]:
    """감싼 PGvector 호출에 시간 제한을 걸고, 실패를 ServiceError로 바꾼다.

    DB 오류 문구에는 넣으려던 값(TIL 본문)이 들어갈 수 있다. 로그에는 예외 종류와 `ids`만 남긴다.
    """
    try:
        async with asyncio.timeout(timeout_seconds):
            yield
    except TimeoutError as exc:
        _log_db_error("PGvector 호출 시간 초과", exc, ids)
        raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE) from exc
    except (SQLAlchemyError, OSError) as exc:
        _log_db_error("PGvector 호출 실패", exc, ids)
        raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE) from exc


def _log_db_error(summary: str, exc: BaseException, ids: dict[str, int]) -> None:
    logger.warning("%s: %s (%s)", summary, type(exc).__name__, ids)
