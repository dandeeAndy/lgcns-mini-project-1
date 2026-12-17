import asyncio
from datetime import date

import httpx
import openai
import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding, Embeddings

from til_ai.config import Settings
from til_ai.errors import ErrorCode, ServiceError
from til_ai.indexing import service
from til_ai.indexing.schemas import IndexRequest
from til_ai.retrieval.chunking import TilPost, build_splitter, split_post
from til_ai.retrieval.vector_store import open_chunk_table

DEFAULT_CONTENT = "## 문제\nN+1이 났다."


def post(post_id: int = 42, member_id: int = 7, content: str = DEFAULT_CONTENT) -> IndexRequest:
    return IndexRequest(
        post_id=post_id,
        member_id=member_id,
        title="JPA 연관관계와 N+1",
        category="DB",
        study_date=date(2026, 12, 3),
        content=content,
    )


def bodies(rows: list) -> list[str]:
    return [row[0].split("\n", 1)[1] for row in rows]


class SlowEmbeddings(Embeddings):
    """`slow`가 든 글은 늦게 임베딩하는 가짜 임베딩."""

    def __init__(self) -> None:
        self.inner = DeterministicFakeEmbedding(size=4)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.inner.embed_documents(texts)

    def embed_query(self, text: str) -> list[float]:
        return self.inner.embed_query(text)

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        if any("slow" in text for text in texts):
            await asyncio.sleep(0.05)
        return self.embed_documents(texts)


class FailingEmbeddings(SlowEmbeddings):
    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        raise openai.APIConnectionError(request=httpx.Request("POST", "https://api.openai.com"))


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, chunk_size=600, chunk_overlap=80)


def test_index_replaces_chunks_with_head_and_metadata(fake_table, fake_store, settings):
    asyncio.run(service.index_post(post(), table=fake_table, settings=settings))

    [(content, vector, metadata)] = fake_store.rows
    assert content == "[JPA 연관관계와 N+1 / 2026-12-03]\n" + DEFAULT_CONTENT
    assert len(vector) == 4
    assert metadata == {
        "member_id": 7,
        "post_id": 42,
        "title": "JPA 연관관계와 N+1",
        "study_date": "2026-12-03",
        "category": "DB",
    }


def test_embedding_failure_keeps_old_chunks(fake_table, fake_store, settings):
    asyncio.run(service.index_post(post(), table=fake_table, settings=settings))
    fake_store.embeddings = FailingEmbeddings()
    fake_store.calls.clear()

    with pytest.raises(ServiceError) as caught:
        asyncio.run(
            service.index_post(post(content="새 내용"), table=fake_table, settings=settings)
        )

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert fake_store.calls == []
    assert bodies(fake_store.rows) == [DEFAULT_CONTENT]


def test_same_post_requests_finish_in_arrival_order(fake_table, fake_store, settings):
    fake_store.embeddings = SlowEmbeddings()

    async def old_edit_then_new_edit() -> None:
        old = asyncio.create_task(
            service.index_post(post(content="slow 옛 수정"), table=fake_table, settings=settings)
        )
        await asyncio.sleep(0)
        await service.index_post(post(content="새 수정"), table=fake_table, settings=settings)
        await old

    asyncio.run(old_edit_then_new_edit())

    assert bodies(fake_store.rows) == ["새 수정"]


def test_delete_waits_for_running_index_of_same_post(fake_table, fake_store, settings):
    fake_store.embeddings = SlowEmbeddings()

    async def index_then_delete() -> None:
        indexing = asyncio.create_task(
            service.index_post(post(content="slow 내용"), table=fake_table, settings=settings)
        )
        await asyncio.sleep(0)
        await service.delete_post(42, table=fake_table)
        await indexing

    asyncio.run(index_then_delete())

    assert fake_store.rows == []


def test_keyed_locks_forget_key_after_last_user():
    locks = service._KeyedLocks()

    async def hold_twice_and_cancel_one() -> None:
        async def hold() -> None:
            async with locks.hold(1):
                await asyncio.sleep(0.01)

        first, waiting = asyncio.create_task(hold()), asyncio.create_task(hold())
        await asyncio.sleep(0)
        waiting.cancel()
        await asyncio.gather(first, waiting, return_exceptions=True)
        await asyncio.gather(hold(), hold())

    asyncio.run(hold_twice_and_cancel_one())

    assert locks._locks == {}


@pytest.mark.pgvector
def test_pgvector_reindex_keeps_count_and_filters_by_member(pgvector_settings):
    embeddings = DeterministicFakeEmbedding(size=8)
    long_content = "\n\n".join(f"## {n}번째\n" + "fetch join을 썼다. " * 40 for n in range(3))
    expected_chunks = len(
        split_post(
            TilPost(
                post_id=1,
                member_id=1,
                title="JPA 연관관계와 N+1",
                category="DB",
                study_date=date(2026, 12, 3),
                content=long_content,
            ),
            build_splitter(pgvector_settings),
        )
    )

    async def scenario() -> dict[str, list]:
        async with open_chunk_table(pgvector_settings, embeddings) as table:

            async def search(member_id: int) -> list:
                return await table.vector_store.asimilarity_search(
                    "fetch join", k=20, filter={"member_id": {"$eq": member_id}}
                )

            for _ in range(2):
                await service.index_post(
                    post(post_id=1, member_id=1, content=long_content),
                    table=table,
                    settings=pgvector_settings,
                )
            await service.index_post(
                post(post_id=2, member_id=2), table=table, settings=pgvector_settings
            )
            found = {"member_1": await search(1), "member_2": await search(2)}
            await service.delete_post(1, table=table)
            found |= {"member_1_after": await search(1), "member_2_after": await search(2)}
        return found

    found = asyncio.run(scenario())

    assert expected_chunks > 1
    assert len(found["member_1"]) == expected_chunks
    assert {doc.metadata["post_id"] for doc in found["member_1"]} == {1}
    assert [doc.metadata["post_id"] for doc in found["member_2"]] == [2]
    assert found["member_1_after"] == []
    assert [doc.metadata["post_id"] for doc in found["member_2_after"]] == [2]
