from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient
from langchain_core.embeddings import Embeddings

from til_ai import main
from til_ai.agents.tutor.resources import TutorResources
from til_ai.api.dependencies import ChatModelDep, ChunkTableDep, TutorResourcesDep
from til_ai.config import Settings
from til_ai.db.til_posts import TilPosts

state_router = APIRouter()


@state_router.get("/state")
def state(
    model: ChatModelDep, table: ChunkTableDep, resources: TutorResourcesDep
) -> dict[str, object]:
    return {
        "model": type(model).__name__,
        "table": type(table).__name__,
        "tutor_table_is_table": resources.chunk_table is table,
        "til_posts": type(resources.til_posts).__name__,
    }


class FakeTable:
    pass


def use_settings(monkeypatch: pytest.MonkeyPatch, **values: str) -> None:
    monkeypatch.setattr(main, "get_settings", lambda: Settings(_env_file=None, **values))


class TableOpener:
    """`open_chunk_table` 대신 가짜 조각 표를 열고, 받은 임베딩과 닫혔는지를 남긴다."""

    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.embeddings: Embeddings | None = None
        self.closed = False

    @asynccontextmanager
    async def __call__(self, _: Settings, embeddings: Embeddings) -> AsyncIterator[FakeTable]:
        self.embeddings = embeddings
        if self.error is not None:
            raise self.error
        try:
            yield FakeTable()
        finally:
            self.closed = True


class TilDbOpener:
    """`open_til_db` 대신 가짜 엔진을 내주고, 받은 설정과 닫혔는지를 남긴다."""

    def __init__(self) -> None:
        self.engine = object()
        self.settings: Settings | None = None
        self.closed = False

    @asynccontextmanager
    async def __call__(self, settings: Settings) -> AsyncIterator[object]:
        self.settings = settings
        try:
            yield self.engine
        finally:
            self.closed = True


def test_lifespan_opens_model_and_table_then_closes_them(monkeypatch):
    use_settings(monkeypatch, openai_api_key="sk-test")
    opener = TableOpener()
    monkeypatch.setattr(main, "open_chunk_table", opener)
    app = main.create_app()
    app.include_router(state_router)

    with TestClient(app) as client:
        res = client.get("/state")
        model = app.state.chat_model
        assert not opener.closed

    assert res.json() == {
        "model": "ChatOpenAI",
        "table": "FakeTable",
        "tutor_table_is_table": True,
        "til_posts": "TilPosts",
    }
    assert opener.closed
    assert model.root_async_client.is_closed()
    assert opener.embeddings.http_async_client.is_closed


def test_startup_fails_without_openai_key(monkeypatch):
    use_settings(monkeypatch, openai_api_key="")
    monkeypatch.setattr(main, "open_chunk_table", TableOpener())
    app = main.create_app()

    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"), TestClient(app):
        pass


def test_startup_fails_and_closes_clients_when_table_cannot_open(monkeypatch):
    use_settings(monkeypatch, openai_api_key="sk-test")
    opener = TableOpener(error=RuntimeError("PGvector에 연결하지 못했습니다."))
    monkeypatch.setattr(main, "open_chunk_table", opener)
    app = main.create_app()

    with pytest.raises(RuntimeError, match="PGvector"), TestClient(app):
        pass

    assert app.state.chat_model.root_async_client.is_closed()
    assert opener.embeddings.http_async_client.is_closed


def test_lifespan_builds_record_lookup_on_til_db_then_closes_it(monkeypatch):
    use_settings(monkeypatch, openai_api_key="sk-test", til_db_timeout_seconds="1.5")
    monkeypatch.setattr(main, "open_chunk_table", TableOpener())
    opener = TilDbOpener()
    monkeypatch.setattr(main, "open_til_db", opener)
    app = main.create_app()

    with TestClient(app):
        resources: TutorResources = app.state.tutor_resources
        assert not opener.closed

    assert resources.til_posts == TilPosts(engine=opener.engine, timeout_seconds=1.5)  # type: ignore[arg-type]
    assert opener.closed
