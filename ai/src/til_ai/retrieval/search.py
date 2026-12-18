"""회원 한 명의 TIL 조각 가운데 질문과 관련된 것을 찾는다."""

from dataclasses import dataclass
from datetime import date
from typing import cast

from langchain_core.callbacks import (
    AsyncCallbackManagerForRetrieverRun,
    CallbackManagerForRetrieverRun,
)
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever

from til_ai.retrieval.embeddings import embed_query
from til_ai.retrieval.vector_store import ChunkMetadata, ChunkTable


@dataclass(frozen=True)
class FoundChunk:
    """검색으로 찾은 조각 하나. `text`는 `[제목 / 날짜]` 머리로 시작한다."""

    post_id: int
    title: str
    study_date: date
    text: str


class MemberChunkRetriever(BaseRetriever):
    """회원 한 명의 조각에서 관련도 점수가 기준 이상인 것을 k개까지 찾는다.

    질문 임베딩과 PGvector 검색을 따로 불러, 각 호출이 자기 시간 제한과 오류 변환을 지킨다.
    """

    table: ChunkTable
    member_id: int
    k: int
    score_threshold: float
    studied_between: tuple[date, date] | None = None

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> list[Document]:
        raise NotImplementedError("MemberChunkRetriever는 ainvoke로 부른다.")

    async def _aget_relevant_documents(
        self, query: str, *, run_manager: AsyncCallbackManagerForRetrieverRun
    ) -> list[Document]:
        vector = await embed_query(self.table.embeddings, query)
        found = await self.table.search(
            vector, member_id=self.member_id, k=self.k, studied_between=self.studied_between
        )
        return [chunk for chunk, score in found if score >= self.score_threshold]


async def search_chunks(
    table: ChunkTable,
    query: str,
    *,
    member_id: int,
    k: int,
    score_threshold: float,
    studied_between: tuple[date, date] | None = None,
) -> list[FoundChunk]:
    """`member_id` 회원의 조각에서 `query`와 관련된 것을 가까운 순서로 돌려준다.

    `studied_between`을 주면 공부한 날이 그 기간(둘 다 포함)인 조각에서만 찾는다.
    """
    retriever = MemberChunkRetriever(
        table=table,
        member_id=member_id,
        k=k,
        score_threshold=score_threshold,
        studied_between=studied_between,
    )
    return [_found(chunk) for chunk in await retriever.ainvoke(query)]


def _found(chunk: Document) -> FoundChunk:
    metadata = cast(ChunkMetadata, chunk.metadata)
    return FoundChunk(
        post_id=metadata["post_id"],
        title=metadata["title"],
        study_date=date.fromisoformat(metadata["study_date"]),
        text=chunk.page_content,
    )
