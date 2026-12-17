import asyncio
from collections.abc import AsyncIterator, Callable
from typing import Any

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from pydantic import Field

from til_ai.api.dependencies import get_chat_model
from til_ai.config import Settings, get_settings
from til_ai.main import create_app

TEST_TOKEN = "test-internal-token"

ClientBuilder = Callable[..., TestClient]


class SpyChatModel(BaseChatModel):
    """`delay`초 뒤 `pieces`를 차례로 돌려주고, `error`가 있으면 그 뒤에 던지는 가짜 채팅 모델.

    받은 메시지는 `received`에 쌓아, 테스트가 모델을 불렀는지 확인할 수 있게 한다.
    """

    pieces: list[str] = ["답"]
    error: Exception | None = None
    delay: float = 0.0
    received: list[list[BaseMessage]] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "spy"

    def _generate(self, messages: list[BaseMessage], *_: Any, **__: Any) -> ChatResult:
        self.received.append(messages)
        if self.error is not None:
            raise self.error
        return ChatResult(generations=[ChatGeneration(message=AIMessage("".join(self.pieces)))])

    async def _astream(
        self, messages: list[BaseMessage], *_: Any, **__: Any
    ) -> AsyncIterator[ChatGenerationChunk]:
        self.received.append(messages)
        await asyncio.sleep(self.delay)
        for piece in self.pieces:
            yield ChatGenerationChunk(message=AIMessageChunk(content=piece))
        if self.error is not None:
            raise self.error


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
def build_client(settings: Settings, spy_model: SpyChatModel) -> ClientBuilder:
    def build(*routers: APIRouter, app_settings: Settings | None = None) -> TestClient:
        app = create_app()
        for router in routers:
            app.include_router(router)
        app.dependency_overrides[get_settings] = lambda: app_settings or settings
        app.dependency_overrides[get_chat_model] = lambda: spy_model
        return TestClient(app, raise_server_exceptions=False)

    return build


@pytest.fixture
def client(build_client: ClientBuilder) -> TestClient:
    return build_client()
