import asyncio
import json
import uuid
from collections.abc import AsyncIterator, Callable, Iterator, Sequence
from typing import Any, cast

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient
from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding, Embeddings
from langchain_core.language_models import BaseChatModel, LanguageModelInput
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage, ToolMessage
from langchain_core.messages.tool import tool_call_chunk
from langchain_core.outputs import ChatGenerationChunk, ChatResult
from langchain_core.runnables import Runnable
from langchain_core.utils.function_calling import convert_to_openai_tool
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


ReplyPart = str | dict[str, Any]


class SpyChatModel(BaseChatModel):
    """정해 둔 답을 스트림으로 돌려주는 가짜 채팅 모델.

    `replies`의 항목 하나가 모델 한 차례 호출의 답이다. 글 조각은 문자열로, Tool 요청은
    `{"name", "args", "id"}` dict로 적는다. `args`가 문자열이면 깨진 JSON도 그대로 보낸다.
    차례가 다 떨어지면 마지막 답을 되풀이한다. `tool_choice`는 기록만 하고 따르지 않는다.
    `delay`초 기다린 뒤 답하고, `error`가 있으면 답 뒤에 던진다.
    받은 메시지는 `received`에, 호출에 묶인 Tool과 `tool_choice`는 `tools`·`tool_choices`에
    쌓는다. OpenAI처럼, Tool 요청마다 답(ToolMessage)이 하나씩 없으면 AssertionError를 낸다.
    """

    replies: list[list[ReplyPart]] = Field(default_factory=lambda: [["답"]])
    error: Exception | None = None
    delay: float = 0.0
    received: list[list[BaseMessage]] = Field(default_factory=list)
    tools: list[list[dict[str, Any]] | None] = Field(default_factory=list)
    tool_choices: list[str | None] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "spy"

    def bind_tools(
        self, tools: Sequence[Any], *, tool_choice: str | None = None, **kwargs: Any
    ) -> Runnable[LanguageModelInput, AIMessage]:
        return self.bind(
            tools=[convert_to_openai_tool(tool) for tool in tools],
            tool_choice=tool_choice,
            **kwargs,
        )

    def _generate(self, messages: list[BaseMessage], *_: Any, **__: Any) -> ChatResult:
        raise NotImplementedError("SpyChatModel은 스트림으로만 부른다.")

    async def _astream(
        self, messages: list[BaseMessage], *_: Any, **kwargs: Any
    ) -> AsyncIterator[ChatGenerationChunk]:
        _assert_every_tool_call_answered(messages)
        self.received.append(list(messages))
        self.tools.append(kwargs.get("tools"))
        self.tool_choices.append(kwargs.get("tool_choice"))
        await asyncio.sleep(self.delay)
        parts = self.replies[min(len(self.received), len(self.replies)) - 1]
        for index, part in enumerate(parts):
            yield ChatGenerationChunk(message=_reply_chunk(part, index))
        if self.error is not None:
            raise self.error


def _reply_chunk(part: ReplyPart, index: int) -> AIMessageChunk:
    if isinstance(part, str):
        return AIMessageChunk(content=part)
    args = part["args"]
    raw_args = args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)
    return AIMessageChunk(
        content="",
        tool_call_chunks=[
            tool_call_chunk(name=part["name"], args=raw_args, id=part["id"], index=index)
        ],
    )


def _assert_every_tool_call_answered(messages: Sequence[BaseMessage]) -> None:
    """Tool 요청이 든 응답 바로 뒤에 요청 id마다 ToolMessage가 하나씩 있는지 본다."""
    waiting: set[str | None] = set()
    for message in messages:
        if isinstance(message, ToolMessage):
            assert message.tool_call_id in waiting, f"요청하지 않은 Tool 답: {message.tool_call_id}"
            waiting.remove(message.tool_call_id)
            continue
        assert not waiting, f"답이 없는 Tool 요청: {waiting}"
        if isinstance(message, AIMessage):
            calls = [*message.tool_calls, *message.invalid_tool_calls]
            waiting = {call["id"] for call in calls}
    assert not waiting, f"답이 없는 Tool 요청: {waiting}"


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
