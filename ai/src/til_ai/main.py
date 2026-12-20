from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager

from fastapi import FastAPI

from til_ai.agentkit.chat_model import build_chat_model, close_chat_model
from til_ai.agents.tutor.agent import build_graph as build_tutor_graph
from til_ai.agents.tutor.resources import TutorResources
from til_ai.api.exception_handlers import register_error_handlers
from til_ai.api.routes import health, internal
from til_ai.config import get_settings
from til_ai.db.connection import open_til_db
from til_ai.db.til_posts import TilPosts
from til_ai.retrieval.embeddings import build_embeddings, close_embeddings
from til_ai.retrieval.vector_store import open_chunk_table


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    async with AsyncExitStack() as stack:
        chat_model = build_chat_model(settings)
        stack.push_async_callback(close_chat_model, chat_model)
        embeddings = build_embeddings(settings)
        stack.push_async_callback(close_embeddings, embeddings)
        chunk_table = await stack.enter_async_context(open_chunk_table(settings, embeddings))
        til_db = await stack.enter_async_context(open_til_db(settings))
        app.state.chunk_table = chunk_table
        resources = TutorResources(
            chunk_table=chunk_table,
            til_posts=TilPosts(engine=til_db, timeout_seconds=settings.til_db_timeout_seconds),
        )
        app.state.tutor_graph = build_tutor_graph(chat_model, resources, settings)
        yield


def create_app() -> FastAPI:
    settings = get_settings()
    is_local = settings.app_env == "local"
    app = FastAPI(
        title="TIL 학습 도우미 AI 서비스",
        docs_url="/docs" if is_local else None,
        redoc_url=None,
        openapi_url="/openapi.json" if is_local else None,
        lifespan=lifespan,
    )
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(internal.router)
    return app


app = create_app()
