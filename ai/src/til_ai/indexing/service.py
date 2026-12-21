"""TIL 글 하나의 조각을 PGvector에 넣고 지운다."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from til_ai.config import Settings
from til_ai.indexing.schemas import IndexRequest
from til_ai.retrieval.chunking import TilPost, build_splitter, split_post
from til_ai.retrieval.embeddings import embed_texts
from til_ai.retrieval.vector_store import ChunkTable


class _KeyedLocks:
    """키마다 asyncio.Lock 하나를 두고, 그 키를 쥐거나 기다리는 요청이 없으면 바로 지운다."""

    def __init__(self) -> None:
        self._locks: dict[int, tuple[asyncio.Lock, int]] = {}

    @asynccontextmanager
    async def hold(self, key: int) -> AsyncIterator[None]:
        lock, users = self._locks.get(key, (asyncio.Lock(), 0))
        self._locks[key] = (lock, users + 1)
        try:
            async with lock:
                yield
        finally:
            lock, users = self._locks[key]
            if users == 1:
                del self._locks[key]
            else:
                self._locks[key] = (lock, users - 1)


# 같은 글의 색인·삭제를 도착한 순서대로 한 줄로 세운다. uvicorn 프로세스 하나 기준이다.
_post_locks = _KeyedLocks()


async def index_post(request: IndexRequest, *, table: ChunkTable, settings: Settings) -> None:
    """글의 조각을 새로 만든 조각으로 바꾼다. 같은 요청을 다시 보내도 결과가 같다.

    임베딩을 표에 쓰기 전에 끝내므로, OpenAI가 실패하면 예전 조각이 그대로 남는다.
    """
    chunks = split_post(_to_post(request), build_splitter(settings))
    async with _post_locks.hold(request.post_id):
        vectors = await embed_texts(table.embeddings, [chunk.page_content for chunk in chunks])
        await table.replace_post(request.post_id, chunks, vectors)


async def delete_post(post_id: int, *, table: ChunkTable) -> None:
    """글의 조각을 모두 지운다. 조각이 없어도 성공이다."""
    async with _post_locks.hold(post_id):
        await table.delete_post(post_id)


def _to_post(request: IndexRequest) -> TilPost:
    return TilPost(
        post_id=request.post_id,
        member_id=request.member_id,
        title=request.title,
        category=request.category,
        study_date=request.study_date,
        content=request.content,
    )
