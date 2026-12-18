import asyncio
import uuid
from collections.abc import Callable, Iterator
from typing import cast

import pytest
from fakes import NOW, FakeTilPosts, FakeVectorStore, SpyChatModel
from fastapi import APIRouter
from fastapi.testclient import TestClient
from langchain_postgres import PGVectorStore
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.ext.asyncio import create_async_engine

from til_ai.agents.tutor.agent import build_graph
from til_ai.agents.tutor.resources import TutorResources
from til_ai.api.dependencies import get_chunk_table, get_now, get_tutor_graph
from til_ai.config import Settings, get_settings
from til_ai.db.til_posts import TilPosts
from til_ai.main import create_app
from til_ai.retrieval.vector_store import ChunkTable, vector_db_url

TEST_TOKEN = "test-internal-token"

ClientBuilder = Callable[..., TestClient]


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
def fake_til_posts() -> FakeTilPosts:
    return FakeTilPosts()


@pytest.fixture
def resources(fake_table: ChunkTable, fake_til_posts: FakeTilPosts) -> TutorResources:
    return TutorResources(chunk_table=fake_table, til_posts=cast(TilPosts, fake_til_posts))


@pytest.fixture
def build_client(
    settings: Settings,
    spy_model: SpyChatModel,
    fake_table: ChunkTable,
    resources: TutorResources,
) -> ClientBuilder:
    def build(*routers: APIRouter, app_settings: Settings | None = None) -> TestClient:
        app = create_app()
        for router in routers:
            app.include_router(router)
        used_settings = app_settings or settings
        graph = build_graph(spy_model, resources, used_settings)
        app.dependency_overrides[get_settings] = lambda: used_settings
        app.dependency_overrides[get_chunk_table] = lambda: fake_table
        app.dependency_overrides[get_tutor_graph] = lambda: graph
        app.dependency_overrides[get_now] = lambda: NOW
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
        pytest.skip(
            f"PGvector에 닿지 않아 건너뜁니다(PGvector가 떠 있는지, VECTOR_DB_* 값 확인): {problem}"
        )
    yield settings
    asyncio.run(_drop_table(settings))


async def _connection_problem(settings: Settings) -> str | None:
    engine = create_async_engine(vector_db_url(settings))
    try:
        async with asyncio.timeout(3), engine.connect():
            return None
    except (SQLAlchemyError, OSError) as exc:
        # 오류 문구에는 계정 이름과 호스트가 들어가므로,
        # 건너뛰는 이유에는 예외 종류와 오류 번호만 적는다.
        cause = exc.orig if isinstance(exc, DBAPIError) else exc
        code = getattr(cause, "sqlstate", None) or ""
        return f"{type(cause).__name__} {code}".rstrip()
    finally:
        await engine.dispose()


async def _drop_table(settings: Settings) -> None:
    engine = create_async_engine(vector_db_url(settings))
    try:
        async with engine.begin() as conn:
            await conn.execute(text(f'DROP TABLE IF EXISTS "{settings.vector_table_name}"'))
    finally:
        await engine.dispose()
