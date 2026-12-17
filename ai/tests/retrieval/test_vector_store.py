import asyncio
import logging

import pytest
from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import create_async_engine

from til_ai.config import Settings
from til_ai.errors import ErrorCode, ServiceError
from til_ai.retrieval.vector_store import (
    FILTER_COLUMNS,
    ChunkMetadata,
    open_chunk_table,
    post_filter,
    vector_db_call,
    vector_db_url,
)

SECRET_TEXT = "비밀번호는 절대 여기 적지 않는다"


def test_url_keeps_special_characters_in_password():
    settings = Settings(
        _env_file=None,
        vector_db_host="pgvector",
        vector_db_port=5433,
        vector_db_name="vectordb",
        vector_db_username="til_vector",
        vector_db_password="p@ss:w/rd",
    )

    url = vector_db_url(settings)

    assert url.drivername == "postgresql+psycopg"
    assert url.password == "p@ss:w/rd"
    assert (url.username, url.host, url.port, url.database) == (
        "til_vector",
        "pgvector",
        5433,
        "vectordb",
    )
    assert "p@ss" not in url.render_as_string(hide_password=True)


def test_filter_columns_are_metadata_keys():
    assert set(FILTER_COLUMNS) <= set(ChunkMetadata.__annotations__)


def test_post_filter_uses_column_key():
    assert post_filter(42) == {"post_id": {"$eq": 42}}
    assert set(post_filter(42)) <= set(FILTER_COLUMNS)


def test_open_fails_with_guide_when_pgvector_is_down():
    settings = Settings(_env_file=None, vector_db_host="127.0.0.1", vector_db_port=1)

    async def open_table() -> None:
        async with open_chunk_table(settings, DeterministicFakeEmbedding(size=8)):
            pass

    with pytest.raises(RuntimeError, match="docker compose up -d pgvector"):
        asyncio.run(open_table())


@pytest.mark.parametrize(
    "error",
    [
        TimeoutError(),
        OperationalError("INSERT ...", {"content": SECRET_TEXT}, Exception(SECRET_TEXT)),
    ],
    ids=["timeout", "db-error"],
)
def test_call_turns_db_failures_into_unavailable_without_logging_values(error, caplog):
    caplog.set_level(logging.WARNING)

    async def call() -> None:
        async with vector_db_call(1.0, post_id=42):
            raise error

    with pytest.raises(ServiceError) as caught:
        asyncio.run(call())

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert "post_id" in caplog.text
    assert SECRET_TEXT not in caplog.text


def test_call_stops_slow_db_call():
    async def call() -> None:
        async with vector_db_call(0.01, post_id=42):
            await asyncio.sleep(1)

    with pytest.raises(ServiceError):
        asyncio.run(call())


def chunk(post_id: int, member_id: int, body: str) -> Document:
    return Document(
        page_content=f"[제목 / 2026-12-03]\n{body}",
        metadata=ChunkMetadata(
            member_id=member_id,
            post_id=post_id,
            title="제목",
            study_date="2026-12-03",
            category="DB",
        ),
    )


@pytest.mark.pgvector
def test_creates_table_with_bigint_filter_columns_once(pgvector_settings):
    embeddings = DeterministicFakeEmbedding(size=8)

    async def open_twice_and_read_columns() -> dict[str, tuple[str, str]]:
        for _ in range(2):
            async with open_chunk_table(pgvector_settings, embeddings):
                pass
        engine = create_async_engine(vector_db_url(pgvector_settings))
        try:
            async with engine.connect() as conn:
                rows = await conn.execute(
                    text(
                        "SELECT column_name, data_type, is_nullable"
                        " FROM information_schema.columns WHERE table_name = :name"
                    ),
                    {"name": pgvector_settings.vector_table_name},
                )
                return {name: (data_type, nullable) for name, data_type, nullable in rows}
        finally:
            await engine.dispose()

    columns = asyncio.run(open_twice_and_read_columns())

    assert columns["member_id"] == ("bigint", "NO")
    assert columns["post_id"] == ("bigint", "NO")


@pytest.mark.pgvector
def test_open_refuses_table_with_other_vector_size(pgvector_settings):
    async def open_with_other_size() -> None:
        async with open_chunk_table(pgvector_settings, DeterministicFakeEmbedding(size=8)):
            pass
        resized = pgvector_settings.model_copy(update={"embedding_dimensions": 4})
        async with open_chunk_table(resized, DeterministicFakeEmbedding(size=4)):
            pass

    with pytest.raises(RuntimeError, match="vector\\(8\\).*EMBEDDING_DIMENSIONS"):
        asyncio.run(open_with_other_size())


@pytest.mark.pgvector
def test_replace_then_read_back_with_metadata(pgvector_settings):
    embeddings = DeterministicFakeEmbedding(size=8)

    async def replace_twice_and_search() -> list[Document]:
        async with open_chunk_table(pgvector_settings, embeddings) as table:
            old = [chunk(1, 7, "옛 조각 하나"), chunk(1, 7, "옛 조각 둘")]
            await table.replace_post(1, old, embeddings.embed_documents(["a", "b"]))
            await table.replace_post(1, [chunk(1, 7, "새 조각")], embeddings.embed_documents(["c"]))
            return await table.vector_store.asimilarity_search(
                "조각", k=10, filter={"member_id": {"$eq": 7}}
            )

    [found] = asyncio.run(replace_twice_and_search())

    assert found.page_content == "[제목 / 2026-12-03]\n새 조각"
    assert found.metadata == {
        "member_id": 7,
        "post_id": 1,
        "title": "제목",
        "study_date": "2026-12-03",
        "category": "DB",
    }
