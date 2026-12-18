"""테스트가 진짜 OpenAI·PGvector·MariaDB와 시계 대신 쓰는 가짜 객체와 값.

fixture는 conftest.py가 만들고, 가짜의 모양이나 값이 필요한 테스트는 이 모듈을 직접 import한다.
"""

import asyncio
import json
from collections.abc import AsyncIterator, Callable, Sequence
from datetime import UTC, date, datetime
from typing import Any

from langchain.tools import ToolRuntime
from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding, Embeddings
from langchain_core.language_models import BaseChatModel, LanguageModelInput
from langchain_core.language_models.chat_models import agenerate_from_stream
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage, ToolMessage
from langchain_core.messages.tool import ToolCall, tool_call, tool_call_chunk
from langchain_core.outputs import ChatGenerationChunk, ChatResult
from langchain_core.runnables import Runnable
from langchain_core.utils.function_calling import convert_to_openai_tool
from pydantic import Field

from til_ai.config import Settings
from til_ai.db.til_posts import CategoryCount, StudiedTils
from til_ai.retrieval.chunking import TilPost, build_splitter, split_post

NOW = datetime(2026, 12, 16, 15, 30, tzinfo=UTC)
"""테스트의 요청 시각. 서울 시간으로 2026-12-17(목) 0시 30분이고, UTC 날짜(12-16)와 다르다."""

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

    async def _agenerate(
        self, messages: list[BaseMessage], *args: Any, **kwargs: Any
    ) -> ChatResult:
        """`streaming=True`인 OpenAI 모델처럼, 스트림을 받지 않는 호출도 스트림으로 답한다."""
        return await agenerate_from_stream(self._astream(messages, *args, **kwargs))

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
            for chunk in _reply_chunks(part, index):
                yield ChatGenerationChunk(message=chunk)
        if self.error is not None:
            raise self.error


def _reply_chunks(part: ReplyPart, index: int) -> list[AIMessageChunk]:
    """답 한 조각을 OpenAI 스트림처럼 보낸다.

    Tool 요청은 첫 조각에 이름과 id만, 뒤 조각들에 인자를 나눠 담는다.
    """
    if isinstance(part, str):
        return [AIMessageChunk(content=part)]
    args = part["args"]
    raw_args = args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)
    half = len(raw_args) // 2
    pieces = [
        tool_call_chunk(name=part["name"], args="", id=part["id"], index=index),
        tool_call_chunk(name=None, args=raw_args[:half], id=None, index=index),
        tool_call_chunk(name=None, args=raw_args[half:], id=None, index=index),
    ]
    return [AIMessageChunk(content="", tool_call_chunks=[piece]) for piece in pieces]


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
    """`ChunkTable`이 쓰는 필터(`$and`, `$eq`, 날짜 `$between`)만 흉내 낸다."""
    if "$and" in filter:
        assert len(filter) == 1 and filter["$and"], f"진짜 저장소가 거절하는 필터: {filter}"
        return all(_matches(metadata, part) for part in filter["$and"])
    for key, condition in filter.items():
        [(operator, value)] = condition.items()
        if operator == "$eq":
            if metadata[key] != value:
                return False
        elif operator == "$between":
            since, until = value
            if not since <= date.fromisoformat(metadata[key]) <= until:
                return False
        else:
            raise AssertionError(f"가짜 저장소가 모르는 필터 연산자: {operator}")
    return True


class FakeTilPosts:
    """TilPosts의 조회 메서드만 흉내 내는 가짜 기록 조회.

    돌려줄 값은 `studied`·`counts`에 둔다. 회원 번호로 거르지 않으므로, 받은 인자는
    `calls`에 (메서드 이름, 인자)로 남겨 테스트가 확인한다. `error`가 있으면 조회에서 던진다.
    """

    def __init__(self) -> None:
        self.studied = StudiedTils(items=[], total=0, by_category=[])
        self.counts: list[CategoryCount] = []
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.error: Exception | None = None

    async def studied_between(
        self, *, member_id: int, since: date, until: date, limit: int
    ) -> StudiedTils:
        self._call("studied_between", member_id=member_id, since=since, until=until, limit=limit)
        return self.studied

    async def count_by_category(self, *, member_id: int) -> list[CategoryCount]:
        self._call("count_by_category", member_id=member_id)
        return self.counts

    def _call(self, name: str, **args: Any) -> None:
        self.calls.append((name, args))
        if self.error is not None:
            raise self.error


def tool_call_with_context(
    name: str,
    args: dict[str, Any],
    context: object,
    *,
    call_id: str = "call_1",
    stream_writer: Callable[[Any], None] = lambda _: None,
) -> ToolCall:
    """그래프의 Tool 실행기가 넣어 주는 실행 정보(`runtime`)를 직접 넣은 Tool 요청.

    그래프 밖에서 Tool을 부르는 테스트가 쓴다. 이 요청으로 부른 Tool은 그래프에서처럼
    `runtime.context`로 `context`를, `runtime.tool_call_id`로 `call_id`를 읽고, 진행 표시는
    `stream_writer`로 내보낸다. 그래프 실행기가 하는 검사(Tool 답의 요청 id 확인 등)는 거치지
    않으므로, 그 검사는 그래프로 도는 테스트가 맡는다.
    """
    runtime = ToolRuntime(
        state={},
        context=context,
        config={},
        stream_writer=stream_writer,
        tool_call_id=call_id,
        store=None,
    )
    return tool_call(name=name, args={**args, "runtime": runtime}, id=call_id)
