import asyncio
import time
from collections.abc import Awaitable, Callable

import httpx
import pytest
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from til_ai.agentkit.chat_model import build_chat_model, close_chat_model, generate_answer
from til_ai.config import Settings
from til_ai.errors import ErrorCode, ServiceError

SPRING_CHAT_TIMEOUT_SECONDS = 30
TEST_DEADLINE_SECONDS = 5

Handler = Callable[[httpx.Request], httpx.Response | Awaitable[httpx.Response]]


def fake_openai(handler: Handler) -> ChatOpenAI:
    return ChatOpenAI(
        model="gpt-4o-mini",
        api_key=SecretStr("sk-test"),
        max_retries=0,
        http_async_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )


def completion(content: str) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "id": "chatcmpl-test",
            "object": "chat.completion",
            "created": 0,
            "model": "gpt-4o-mini",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        },
    )


def error(status_code: int, code: str | None = None) -> Handler:
    body = {"error": {"message": "fake", "type": code, "code": code}}
    return lambda _: httpx.Response(status_code, json=body)


def read_timeout(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("fake", request=request)


async def slow_completion(_: httpx.Request) -> httpx.Response:
    await asyncio.sleep(1)
    return completion("늦은 답")


def ask(model: ChatOpenAI, deadline_seconds: float = TEST_DEADLINE_SECONDS) -> str:
    return asyncio.run(
        generate_answer(
            model=model,
            messages=[HumanMessage("질문")],
            deadline_seconds=deadline_seconds,
        )
    )


def test_build_chat_model_uses_settings():
    settings = Settings(
        _env_file=None,
        openai_api_key="sk-test",
        chat_model="gpt-4o-mini",
        chat_temperature=0.1,
        chat_max_tokens=123,
        chat_timeout_seconds=5,
        chat_max_retries=0,
    )

    model = build_chat_model(settings)

    assert model.model_name == "gpt-4o-mini"
    assert model.temperature == 0.1
    assert model.max_tokens == 123
    assert model.request_timeout == 5
    assert model.max_retries == 0
    assert model.openai_api_key.get_secret_value() == "sk-test"


def test_build_chat_model_rejects_empty_api_key():
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        build_chat_model(Settings(_env_file=None, openai_api_key=""))


def test_close_chat_model_closes_async_connections():
    model = build_chat_model(Settings(_env_file=None, openai_api_key="sk-test"))

    asyncio.run(close_chat_model(model))

    assert model.root_async_client.is_closed()


def test_default_deadline_ends_before_spring_timeout():
    deadline = Settings.model_fields["chat_deadline_seconds"].default

    assert deadline < SPRING_CHAT_TIMEOUT_SECONDS


def test_generate_answer_returns_reply_text():
    model = fake_openai(lambda _: completion("N+1은 연관 조회가 반복되는 문제입니다."))

    assert ask(model) == "N+1은 연관 조회가 반복되는 문제입니다."


@pytest.mark.parametrize(
    ("handler", "code"),
    [
        (error(429), ErrorCode.AI_RATE_LIMITED),
        (error(429, "insufficient_quota"), ErrorCode.AI_UNAVAILABLE),
        (error(401), ErrorCode.AI_UNAVAILABLE),
        (error(500), ErrorCode.AI_UNAVAILABLE),
        (read_timeout, ErrorCode.AI_UNAVAILABLE),
    ],
    ids=["rate-limit", "quota-exhausted", "bad-key", "server-error", "timeout"],
)
def test_generate_answer_turns_openai_errors_into_service_errors(handler, code):
    with pytest.raises(ServiceError) as caught:
        ask(fake_openai(handler))

    assert caught.value.code is code


def test_generate_answer_gives_up_at_deadline():
    started = time.monotonic()

    with pytest.raises(ServiceError) as caught:
        ask(fake_openai(slow_completion), deadline_seconds=0.05)

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert time.monotonic() - started < 0.5
