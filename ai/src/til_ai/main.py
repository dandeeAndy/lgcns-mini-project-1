from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from til_ai.agentkit.chat_model import build_chat_model, close_chat_model
from til_ai.api.exception_handlers import register_error_handlers
from til_ai.api.routes import chat, health
from til_ai.config import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    chat_model = build_chat_model(get_settings())
    app.state.chat_model = chat_model
    yield
    await close_chat_model(chat_model)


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
    app.include_router(chat.router)
    return app


app = create_app()
