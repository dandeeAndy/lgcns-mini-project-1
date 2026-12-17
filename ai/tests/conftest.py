import asyncio
import uuid
from collections.abc import AsyncIterator, Callable, Iterator, Sequence
from typing import Any, cast

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient
from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding, Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from langchain_postgres import PGVectorStore
from pydantic import Field
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.ext.asyncio import create_async_engine

from til_ai.api.dependencies import get_chat_model, get_chunk_table
from til_ai.config import Settings, get_settings
from til_ai.main import create_app
from til_ai.retrieval.chunking import TilPost, build_splitter, split_post
from til_ai.retrieval.vector_store import ChunkTable, vector_db_url

TEST_TOKEN = "test-internal-token"

ClientBuilder = Callable[..., TestClient]


class SpyChatModel(BaseChatModel):
    """`delay`초 뒤 `pieces`를 차례로 돌려주고, `error`가 있으면 그 뒤에 던지는 가짜 채팅 모델.

    받은 메시지는 `received`에 쌓아, 테스트가 모델을 불렀는지 확인할 수 있게 한다.
    """

    pieces: list[str] = ["답"]
    error: Exception | None = None
    delay: float = 0.0
    received: list[list[BaseMessage]] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "spy"

    def _generate(self, messages: list[BaseMessage], *_: Any, **__: Any) -> ChatResult:
        self.received.append(messages)
        if self.error is not None:
            raise self.error
        return ChatResult(generations=[ChatGeneration(message=AIMessage("".join(self.pieces)))])

    async def _astream(
        self, messages: list[BaseMessage], *_: Any, **__: Any
    ) -> AsyncIterator[ChatGenerationChunk]:
        self.received.append(messages)
        await asyncio.sleep(self.delay)
        for piece in self.pieces:
            yield ChatGenerationChunk(message=AIMessageChunk(content=piece))
        if self.error is not None:
            raise self.error


class FakeVectorStore:
    """ChunkTable이 부르는 PGVectorStore 메서드만 흉내 내는 가짜 저장소.

    조각은 `rows`에 (본문, 벡터, 메타데이터)로 쌓고, 부른 메서드는 `calls`에, 검색의
    (필터, k)는 `searches`에 남긴다. `error`가 있으면 DB 메서드에서 던진다.
    검색은 질의 벡터를 보지 않는다. 거리는 글 번호별로 `distances`에 정하고(없으면 0),
    `found_per_search`에 dict를 넣어 두면 검색 한 번마다 하나씩 꺼내 그 글들만 그 거리로 찾는다.
    """

    def __init__(self) -> None:
        self.embeddings: Embeddings = DeterministicFakeEmbedding(size=4)
        self.rows: list[tuple[str, list[float], dict[str, Any]]] = []
        self.calls: list[str] = []
        self.searches: list[tuple[dict[str, Any], int]] = []
        self.error: Exception | None = None
        self.distances: dict[int, float] = {}
        self.found_per_search: list[dict[int, float]] = []

    def add_post(self, post: TilPost) -> None:
        """색인과 같은 규칙으로 글을 조각내어 넣는다."""
        for chunk in split_post(post, build_splitter(Settings(_env_file=None))):
            self.rows.append((chunk.page_content, [0.0] * 4, chunk.metadata))

    async def adelete(self, *, filter: dict[str, Any]) -> None:
        self._call("delete")
        self.rows = [row for row in self.rows if not _matches(row[2], filter)]

    async def aadd_embeddings(
        self,
        texts: Sequence[str],
        embeddings: Sequence[list[float]],
        *,
        metadatas: Sequence[dict[str, Any]],
    ) -> None:
        self._call("add")
        self.rows.extend(zip(texts, embeddings, metadatas, strict=True))

    async def asimilarity_search_with_score_by_vector(
        self, embedding: list[float], *, k: int, filter: dict[str, Any]
    ) -> list[tuple[Document, float]]:
        self._call("search")
        self.searches.append((filter, k))
        distances = self.found_per_search.pop(0) if self.found_per_search else None
        found = [
            (
                Document(page_content=text, metadata=dict(metadata)),
                (distances or self.distances).get(metadata["post_id"], 0.0),
            )
            for text, _, metadata in self.rows
            if _matches(metadata, filter)
            and (distances is None or metadata["post_id"] in distances)
        ]
        return sorted(found, key=lambda pair: pair[1])[:k]

    def _call(self, name: str) -> None:
        self.calls.append(name)
        if self.error is not None:
            raise self.error


def _matches(metadata: dict[str, Any], filter: dict[str, Any]) -> bool:
    return all(metadata[key] == condition["$eq"] for key, condition in filter.items())


@pytest.fixture
def internal_token() -> str:
    return TEST_TOKEN


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, ai_internal_token=TEST_TOKEN)


@pytest.fixture
def spy_model() -> SpyChatModel:
    return SpyChatModel()


@pytest.fixture
def fake_store() -> FakeVectorStore:
    return FakeVectorStore()


@pytest.fixture
def fake_table(fake_store: FakeVectorStore) -> ChunkTable:
    return ChunkTable(vector_store=cast(PGVectorStore, fake_store), timeout_seconds=1.0)


@pytest.fixture
def build_client(
    settings: Settings, spy_model: SpyChatModel, fake_table: ChunkTable
) -> ClientBuilder:
    def build(*routers: APIRouter, app_settings: Settings | None = None) -> TestClient:
        app = create_app()
        for router in routers:
            app.include_router(router)
        app.dependency_overrides[get_settings] = lambda: app_settings or settings
        app.dependency_overrides[get_chat_model] = lambda: spy_model
        app.dependency_overrides[get_chunk_table] = lambda: fake_table
        return TestClient(app, raise_server_exceptions=False)

    return build


@pytest.fixture
def client(build_client: ClientBuilder) -> TestClient:
    return build_client()


@pytest.fixture
def pgvector_settings() -> Iterator[Settings]:
    """루트 .env(또는 환경 변수)에서 PGvector 접속 값만 가져온 설정.

    나머지 값은 기본값으로 고정하고, 테스트마다 새 표를 쓰고 끝나면 지운다.
    PGvector에 닿지 않으면 그 테스트를 건너뛰고, 그 이유를 요약에 남긴다.
    """
    local = Settings()
    if not local.vector_db_password.get_secret_value():
        pytest.skip("VECTOR_DB_PASSWORD가 비어 있어 PGvector 통합 테스트를 건너뜁니다.")
    settings = Settings(
        _env_file=None,
        vector_db_host=local.vector_db_host,
        vector_db_port=local.vector_db_port,
        vector_db_name=local.vector_db_name,
        vector_db_username=local.vector_db_username,
        vector_db_password=local.vector_db_password,
        vector_db_timeout_seconds=3.0,
        vector_table_name=f"til_chunk_test_{uuid.uuid4().hex[:8]}",
        embedding_dimensions=8,
        chunk_size=600,
        chunk_overlap=80,
    )
    problem = asyncio.run(_connection_problem(settings))
    if problem:
        pytest.skip(f"PGvector에 닿지 않아 건너뜁니다: {problem}")
    yield settings
    asyncio.run(_drop_table(settings))


async def _connection_problem(settings: Settings) -> str | None:
    engine = create_async_engine(vector_db_url(settings))
    try:
        async with asyncio.timeout(3), engine.connect():
            return None
    except (SQLAlchemyError, OSError) as exc:
        cause = exc.orig if isinstance(exc, DBAPIError) else exc
        return f"{type(cause).__name__}: {str(cause).splitlines()[0] if str(cause) else ''}"
    finally:
        await engine.dispose()


async def _drop_table(settings: Settings) -> None:
    engine = create_async_engine(vector_db_url(settings))
    try:
        async with engine.begin() as conn:
            await conn.execute(text(f'DROP TABLE IF EXISTS "{settings.vector_table_name}"'))
    finally:
        await engine.dispose()
