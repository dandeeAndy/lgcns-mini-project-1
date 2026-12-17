"""학습 튜터가 모델에게 주는 Tool. 요청마다 질문한 회원의 번호를 묶어 새로 만든다."""

from collections.abc import Sequence

from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool, tool

from til_ai.config import Settings
from til_ai.retrieval.search import FoundChunk, search_chunks
from til_ai.retrieval.vector_store import ChunkTable

SEARCH_TOOL = "search_my_tils"

NO_CHUNKS_FOUND = "찾은 조각 없음"
"""관련 조각이 없을 때 모델에게 돌려주는 글. 이때 할 일은 prompt.md가 정한다."""

CHUNK_TAG = "til"
"""모델에게 주는 검색 결과에서 조각 하나를 감싸는 태그.

TIL 본문의 `---` 같은 줄과 조각 경계가 섞이지 않게 한다.
"""


def build_tools(table: ChunkTable, *, member_id: int, settings: Settings) -> list[BaseTool]:
    """`member_id` 회원의 글만 읽는 Tool 목록을 만든다. 모델은 회원 번호를 고를 수 없다."""

    @tool(SEARCH_TOOL, response_format="content_and_artifact", parse_docstring=True)
    async def search_my_tils(query: str) -> tuple[str, list[FoundChunk]]:
        """사용자가 쓴 TIL에서 검색어와 관련된 조각을 찾는다.

        Args:
            query: 찾을 내용을 담은 검색어.
        """
        found = await search_chunks(
            table,
            query,
            member_id=member_id,
            k=settings.retrieval_k,
            score_threshold=settings.retrieval_score_threshold,
        )
        return chunks_for_model(found), found

    return [search_my_tils]


def chunks_for_model(found: Sequence[FoundChunk]) -> str:
    if not found:
        return NO_CHUNKS_FOUND
    return "\n".join(f"<{CHUNK_TAG}>\n{chunk.text}\n</{CHUNK_TAG}>" for chunk in found)


def found_chunks(result: ToolMessage) -> list[FoundChunk]:
    """검색 Tool의 답에서 찾은 조각 목록을 꺼낸다. 다른 Tool의 답이나 오류 답이면 빈 목록이다."""
    if result.name != SEARCH_TOOL or result.status != "success":
        return []
    return list(result.artifact)
