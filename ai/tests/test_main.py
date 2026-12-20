from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Any

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient
from langchain_core.embeddings import Embeddings

from til_ai import main
from til_ai.agents.tutor.resources import TutorResources
from til_ai.api.dependencies import ChunkTableDep, TutorGraphDep
from til_ai.config import Settings
from til_ai.db.til_posts import TilPosts

state_router = APIRouter()


@state_router.get("/state")
def state(graph: TutorGraphDep, table: ChunkTableDep) -> dict[str, object]:
    return {"graph": type(graph).__name__, "table": type(table).__name__}


class Recorder:
    """감싼 함수를 그대로 부르고, 받은 인자와 돌려준 값을 남긴다."""

    def __init__(self, func: Callable[..., Any]) -> None:
        self.func = func
        self.calls: list[tuple[Any, ...]] = []
        self.results: list[Any] = []

    def __call__(self, *args: Any) -> Any:
        result = self.func(*args)
        self.calls.append(args)
        self.results.append(result)
        return result


def record(monkeypatch: pytest.MonkeyPatch, name: str) -> Recorder:
    """`main`이 부르는 `name` 함수를 `Recorder`로 바꾼다."""
    recorder = Recorder(getattr(main, name))
    monkeypatch.setattr(main, name, recorder)
    return recorder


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


def test_lifespan_builds_tutor_graph_once_then_closes_model_and_table(monkeypatch):
    use_settings(monkeypatch, openai_api_key="sk-test")
    opener = TableOpener()
    monkeypatch.setattr(main, "open_chunk_table", opener)
    models = record(monkeypatch, "build_chat_model")
    graphs = record(monkeypatch, "build_tutor_graph")
    app = main.create_app()
    app.include_router(state_router)

    with TestClient(app) as client:
        first = client.get("/state")
        second = client.get("/state")
        table = app.state.chunk_table
        assert not opener.closed

    assert first.json() == second.json() == {"graph": "CompiledStateGraph", "table": "FakeTable"}
    [(model, resources, _)] = graphs.calls
    assert model is models.results[0]
    assert type(model).__name__ == "ChatOpenAI"
    assert resources.chunk_table is table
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
    models = record(monkeypatch, "build_chat_model")
    app = main.create_app()

    with pytest.raises(RuntimeError, match="PGvector"), TestClient(app):
        pass

    [model] = models.results
    assert model.root_async_client.is_closed()
    assert opener.embeddings.http_async_client.is_closed


def test_lifespan_builds_record_lookup_on_til_db_then_closes_it(monkeypatch):
    use_settings(monkeypatch, openai_api_key="sk-test", til_db_timeout_seconds="1.5")
    monkeypatch.setattr(main, "open_chunk_table", TableOpener())
    opener = TilDbOpener()
    monkeypatch.setattr(main, "open_til_db", opener)
    graphs = record(monkeypatch, "build_tutor_graph")
    app = main.create_app()

    with TestClient(app):
        assert not opener.closed

    [(_, resources, _)] = graphs.calls
    assert isinstance(resources, TutorResources)
    assert resources.til_posts == TilPosts(engine=opener.engine, timeout_seconds=1.5)  # type: ignore[arg-type]
    assert opener.closed
