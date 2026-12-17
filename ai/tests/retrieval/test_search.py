import asyncio
from datetime import date

import httpx
import openai
import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding, Embeddings
from sqlalchemy.exc import OperationalError

from til_ai.errors import ErrorCode, ServiceError
from til_ai.retrieval.chunking import TilPost, build_splitter, split_post
from til_ai.retrieval.search import FoundChunk, search_chunks
from til_ai.retrieval.vector_store import open_chunk_table


def post(post_id: int, member_id: int, title: str, content: str) -> TilPost:
    return TilPost(
        post_id=post_id,
        member_id=member_id,
        title=title,
        category="DB",
        study_date=date(2026, 12, 3),
        content=content,
    )


def add_posts(store, *posts: TilPost) -> None:
    for each in posts:
        store.add_post(each)


def search(table, query: str = "N+1", *, member_id: int = 1, k: int = 4, threshold: float = 0.3):
    return asyncio.run(
        search_chunks(table, query, member_id=member_id, k=k, score_threshold=threshold)
    )


class RateLimitedEmbeddings(Embeddings):
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError

    def embed_query(self, text: str) -> list[float]:
        raise NotImplementedError

    async def aembed_query(self, text: str) -> list[float]:
        response = httpx.Response(429, request=httpx.Request("POST", "https://api.openai.com"))
        raise openai.RateLimitError(
            "limit", response=response, body={"code": "rate_limit_exceeded"}
        )


def test_search_returns_typed_chunks_of_member_only(fake_table, fake_store):
    add_posts(
        fake_store,
        post(1, 1, "JPA와 N+1", "fetch join을 썼다."),
        post(2, 2, "남의 N+1", "batch size를 썼다."),
    )

    found = search(fake_table, member_id=1)

    assert found == [
        FoundChunk(
            post_id=1,
            title="JPA와 N+1",
            study_date=date(2026, 12, 3),
            text="[JPA와 N+1 / 2026-12-03]\nfetch join을 썼다.",
        )
    ]
    assert fake_store.searches == [({"member_id": {"$eq": 1}}, 4)]


def test_search_passes_k_and_drops_chunks_below_score_threshold(fake_table, fake_store):
    add_posts(
        fake_store,
        post(1, 1, "가까운 글", "가깝다."),
        post(2, 1, "먼 글", "멀다."),
    )
    fake_store.distances = {1: 0.2, 2: 0.8}

    found = search(fake_table, k=7, threshold=0.3)

    assert [chunk.title for chunk in found] == ["가까운 글"]
    assert fake_store.searches[0][1] == 7


def test_search_keeps_chunk_exactly_at_threshold(fake_table, fake_store):
    add_posts(fake_store, post(1, 1, "경계 글", "경계."))
    fake_store.distances = {1: 0.5}

    assert [chunk.title for chunk in search(fake_table, threshold=0.5)] == ["경계 글"]


def test_search_requires_member_id(fake_table):
    with pytest.raises(TypeError):
        asyncio.run(search_chunks(fake_table, "N+1", k=4, score_threshold=0.3))  # type: ignore[call-arg]


def test_search_turns_embedding_errors_into_service_errors(fake_table, fake_store):
    fake_store.embeddings = RateLimitedEmbeddings()

    with pytest.raises(ServiceError) as caught:
        search(fake_table)

    assert caught.value.code is ErrorCode.AI_RATE_LIMITED
    assert fake_store.calls == []


def test_search_turns_db_errors_into_service_errors(fake_table, fake_store):
    fake_store.error = OperationalError("SELECT ...", {}, Exception("connection refused"))

    with pytest.raises(ServiceError) as caught:
        search(fake_table)

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE


@pytest.mark.pgvector
def test_pgvector_search_finds_only_chunks_of_member(pgvector_settings):
    embeddings = DeterministicFakeEmbedding(size=8)

    async def scenario() -> dict[int, list[FoundChunk]]:
        async with open_chunk_table(pgvector_settings, embeddings) as table:
            for each in (
                post(1, 1, "JPA와 N+1", "fetch join을 썼다."),
                post(2, 2, "남의 N+1", "fetch join을 썼다."),
            ):
                chunks = split_post(each, build_splitter(pgvector_settings))
                vectors = await embeddings.aembed_documents([c.page_content for c in chunks])
                await table.replace_post(each.post_id, chunks, vectors)
            query = "[JPA와 N+1 / 2026-12-03]\nfetch join을 썼다."
            return {
                member_id: await search_chunks(
                    table, query, member_id=member_id, k=4, score_threshold=-1.0
                )
                for member_id in (1, 2, 3)
            }

    found = asyncio.run(scenario())

    assert [chunk.post_id for chunk in found[1]] == [1]
    assert [chunk.post_id for chunk in found[2]] == [2]
    assert found[3] == []
