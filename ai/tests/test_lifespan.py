from typing import Annotated

import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient
from langchain_core.language_models import BaseChatModel

from til_ai import main
from til_ai.api.dependencies import get_chat_model
from til_ai.config import Settings

model_router = APIRouter()


@model_router.get("/model-type")
def model_type(model: Annotated[BaseChatModel, Depends(get_chat_model)]) -> dict[str, str]:
    return {"type": type(model).__name__}


def use_settings(monkeypatch: pytest.MonkeyPatch, **values: str) -> None:
    monkeypatch.setattr(main, "get_settings", lambda: Settings(_env_file=None, **values))


def test_lifespan_creates_chat_model_and_closes_it(monkeypatch):
    use_settings(monkeypatch, openai_api_key="sk-test")
    app = main.create_app()
    app.include_router(model_router)

    with TestClient(app) as client:
        res = client.get("/model-type")
        model = app.state.chat_model

    assert res.json() == {"type": "ChatOpenAI"}
    assert model.root_async_client.is_closed()


def test_startup_fails_without_openai_key(monkeypatch):
    use_settings(monkeypatch, openai_api_key="")
    app = main.create_app()

    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"), TestClient(app):
        pass
