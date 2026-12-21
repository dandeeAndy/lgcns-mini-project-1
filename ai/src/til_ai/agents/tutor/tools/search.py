"""사용자의 TIL 내용에서 검색어와 관련된 조각을 찾는 Tool."""

from collections.abc import Sequence
from typing import Annotated, Any

from langchain.tools import ToolRuntime
from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool, tool
from langgraph.types import Command
from pydantic import Field, StringConstraints

from til_ai.agents.tutor.context import TutorContext
from til_ai.agents.tutor.schemas import SEARCHING, Source
from til_ai.config import Settings
from til_ai.retrieval.search import FoundChunk, search_chunks
from til_ai.retrieval.vector_store import ChunkTable

SEARCH_TOOL = "search_my_tils"

NO_CHUNKS_FOUND = "찾은 조각 없음"
"""관련 조각이 없을 때 모델에게 돌려주는 글. 이때 할 일은 Tool 설명에 있다."""

CHUNK_TAG = "til"
"""모델에게 주는 검색 결과에서 조각 하나를 감싸는 태그.

TIL 본문의 `---` 같은 줄과 조각 경계가 섞이지 않게 한다.
"""


def make_search_tool(chunk_table: ChunkTable, settings: Settings) -> BaseTool:
    """질문한 회원의 조각만 찾는 검색 Tool을 만든다.

    Tool은 실행할 때마다 회원 번호와 오늘을 실행 문맥(`TutorContext`)에서 읽는다.
    찾기 전에 진행 표시를 내보내고, 찾은 글은 Tool 답과 함께 그래프 상태의 `sources`에 더한다.
    """
    max_days = settings.tutor.recent_tils_max_days

    @tool(SEARCH_TOOL, parse_docstring=True)
    async def search_my_tils(
        query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)],
        days: Annotated[int | None, Field(ge=1, le=max_days)] = None,
        *,
        runtime: ToolRuntime[TutorContext],
    ) -> Command[Any]:
        """사용자가 쓴 TIL 본문에서 검색어와 뜻이 가까운 조각을 찾는다.
        결과의 조각 하나는 <til>과 </til> 사이에 있고 "[제목 / 날짜]"로 시작한다.
        날짜는 사용자가 글에 적은 공부한 날이다.
        결과가 "찾은 조각 없음"이거나 질문과 관련 없는 조각뿐이면
        다른 낱말로 검색어를 바꿔 다시 부른다.

        Args:
            query: 질문의 핵심 낱말로 만든 짧은 검색어.
                조각에는 과목 이름이 없으므로 과목 이름만으로 찾지 않는다.
            days: 최근 며칠 동안 공부한 글에서만 찾을 때, 오늘을 포함한 날 수.
                질문에 기간을 나타내는 말이 없으면 넣지 않는다.
                검색어를 바꿔 다시 부를 때도 같은 값을 준다.
                기간이 오늘로 끝나지 않으면(예: 어제, 지난주) 그 기간의 첫날부터
                오늘까지를 덮는 값을 주고, 결과에서 그 기간의 날짜인 조각만 쓴다.
        """
        runtime.stream_writer(SEARCHING)
        context = runtime.context
        found = await search_chunks(
            chunk_table,
            query,
            member_id=context.member_id,
            k=settings.retrieval_k,
            score_threshold=settings.retrieval_score_threshold,
            studied_between=context.recent_period(days) if days is not None else None,
        )
        answer = ToolMessage(
            chunks_for_model(found), tool_call_id=runtime.tool_call_id, name=SEARCH_TOOL
        )
        return Command(update={"messages": [answer], "sources": found_sources(found)})

    return search_my_tils


def chunks_for_model(found: Sequence[FoundChunk]) -> str:
    if not found:
        return NO_CHUNKS_FOUND
    return "\n".join(f"<{CHUNK_TAG}>\n{chunk.text}\n</{CHUNK_TAG}>" for chunk in found)


def found_sources(found: Sequence[FoundChunk]) -> list[Source]:
    """찾은 조각의 글을 찾은 순서대로 출처로 바꾼다. 같은 글이 여러 번 있을 수 있다."""
    return [
        Source(post_id=chunk.post_id, title=chunk.title, study_date=chunk.study_date)
        for chunk in found
    ]
