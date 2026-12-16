from fastapi import FastAPI

from til_ai.api.exception_handlers import register_error_handlers
from til_ai.api.routes import health
from til_ai.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    is_local = settings.app_env == "local"
    app = FastAPI(
        title="TIL 학습 도우미 AI 서비스",
        docs_url="/docs" if is_local else None,
        redoc_url=None,
        openapi_url="/openapi.json" if is_local else None,
    )
    register_error_handlers(app)
    app.include_router(health.router)
    return app


app = create_app()
