import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator, Callable
from typing import Any

import httpx
import pytest
from langchain_core.callbacks import AsyncCallbackHandler
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from til_ai.agentkit.chat_model import (
    build_chat_model,
    close_chat_model,
    model_call_errors,
    warn_if_cut,
)
from til_ai.config import Settings
from til_ai.errors import ErrorCode, ServiceError

Handler = Callable[[httpx.Request], httpx.Response]

RETRY_BACKOFF_ALLOWANCE_SECONDS = 2


def fake_openai(handler: Handler, **options: float) -> ChatOpenAI:
    return ChatOpenAI(
        model="gpt-4o-mini",
        api_key=SecretStr("sk-test"),
        max_retries=0,
        streaming=True,
        stream_usage=True,
        http_async_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
        **options,
    )


def chunk(delta: dict[str, str], finish_reason: str | None = None) -> bytes:
    body = {
        "id": "chatcmpl-test",
        "object": "chat.completion.chunk",
        "created": 0,
        "model": "gpt-4o-mini",
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish_reason}],
    }
    return f"data: {json.dumps(body)}\n\n".encode()


USAGE_CHUNK = (
    "data: "
    + json.dumps(
        {
            "id": "chatcmpl-test",
            "object": "chat.completion.chunk",
            "created": 0,
            "model": "gpt-4o-mini",
            "choices": [],
            "usage": {"prompt_tokens": 3, "completion_tokens": 2, "total_tokens": 5},
        }
    )
    + "\n\n"
).encode()


def streamed(*pieces: str, finish_reason: str = "stop", refusal: str | None = None) -> Handler:
    body = b"".join(chunk({"content": piece}) for piece in pieces)
    if refusal is not None:
        body += chunk({"refusal": refusal})
    body += chunk({}, finish_reason) + USAGE_CHUNK + b"data: [DONE]\n\n"
    return lambda _: httpx.Response(
        200, content=body, headers={"content-type": "text/event-stream"}
    )


def error(status_code: int, code: str | None = None) -> Handler:
    body = {"error": {"message": "fake", "type": code, "code": code}}
    return lambda _: httpx.Response(status_code, json=body)


class BrokenStream(httpx.AsyncByteStream):
    async def __aiter__(self) -> AsyncIterator[bytes]:
        yield chunk({"content": "앞부분"})
        raise httpx.ReadTimeout("fake")


class StalledStream(httpx.AsyncByteStream):
    async def __aiter__(self) -> AsyncIterator[bytes]:
        yield chunk({"content": "앞부분"})
        for _ in range(20):
            await asyncio.sleep(0.05)
            yield b": keepalive\n\n"
        yield b"data: [DONE]\n\n"


def stream_of(stream: httpx.AsyncByteStream) -> Handler:
    return lambda _: httpx.Response(
        200, stream=stream, headers={"content-type": "text/event-stream"}
    )


class TokenCollector(AsyncCallbackHandler):
    """스트림으로 받은 글 조각을 모은다. 그래프가 글을 오는 대로 내보낼 때 쓰는 길과 같다."""

    def __init__(self) -> None:
        self.tokens: list[str] = []

    async def on_llm_new_token(self, token: str, **kwargs: Any) -> None:
        self.tokens.append(token)


def ask(model: ChatOpenAI) -> tuple[BaseMessage, list[str]]:
    """그래프의 모델 노드처럼 `ainvoke`로 한 차례 불러, 답과 스트림으로 받은 글 조각을 돌려준다."""
    collector = TokenCollector()

    async def call() -> BaseMessage:
        with model_call_errors():
            return await model.ainvoke([HumanMessage("질문")], config={"callbacks": [collector]})

    reply = asyncio.run(call())
    return reply, texts(collector.tokens)


def texts(pieces: list[str]) -> list[str]:
    return [piece for piece in pieces if piece]


def test_build_chat_model_uses_settings():
    settings = Settings(
        _env_file=None,
        openai_api_key="sk-test",
        chat_model="gpt-4o-mini",
        chat_temperature=0.1,
        chat_max_tokens=123,
        chat_timeout_seconds=5,
        chat_max_retries=0,
        chat_stream_chunk_timeout_seconds=7,
    )

    model = build_chat_model(settings)

    assert model.model_name == "gpt-4o-mini"
    assert model.temperature == 0.1
    assert model.max_tokens == 123
    assert model.request_timeout == 5
    assert model.max_retries == 0
    assert model.streaming is True
    assert model.stream_chunk_timeout == 7
    assert model.stream_usage is True
    assert model.openai_api_key.get_secret_value() == "sk-test"


def test_build_chat_model_rejects_empty_api_key():
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        build_chat_model(Settings(_env_file=None, openai_api_key=""))


def test_stream_can_open_within_chunk_timeout_even_after_retry():
    settings = Settings(_env_file=None)
    every_attempt = settings.chat_timeout_seconds * (settings.chat_max_retries + 1)

    assert (
        every_attempt + RETRY_BACKOFF_ALLOWANCE_SECONDS < settings.chat_stream_chunk_timeout_seconds
    )


def test_close_chat_model_closes_async_connections():
    model = build_chat_model(Settings(_env_file=None, openai_api_key="sk-test"))

    asyncio.run(close_chat_model(model))

    assert model.root_async_client.is_closed()


def test_model_call_streams_text_pieces_in_order():
    model = fake_openai(streamed("N+1은 ", "반복 조회 ", "문제입니다."))

    reply, pieces = ask(model)

    assert pieces == ["N+1은 ", "반복 조회 ", "문제입니다."]
    assert reply.text == "N+1은 반복 조회 문제입니다."


def test_model_call_reads_streamed_tool_call():
    tool_call = {"index": 0, "id": "call_1", "type": "function"}
    body = (
        chunk(
            {"tool_calls": [{**tool_call, "function": {"name": "search_my_tils", "arguments": ""}}]}
        )
        + chunk({"tool_calls": [{"index": 0, "function": {"arguments": '{"query": "N+1"}'}}]})
        + chunk({}, "tool_calls")
        + USAGE_CHUNK
        + b"data: [DONE]\n\n"
    )
    model = fake_openai(
        lambda _: httpx.Response(200, content=body, headers={"content-type": "text/event-stream"})
    )

    reply, pieces = ask(model)

    assert pieces == []
    assert reply.tool_calls == [
        {"name": "search_my_tils", "args": {"query": "N+1"}, "id": "call_1", "type": "tool_call"}
    ]


@pytest.mark.parametrize(
    ("handler", "code"),
    [
        (error(429), ErrorCode.AI_RATE_LIMITED),
        (error(429, "insufficient_quota"), ErrorCode.AI_UNAVAILABLE),
        (error(401), ErrorCode.AI_UNAVAILABLE),
        (error(500), ErrorCode.AI_UNAVAILABLE),
        (stream_of(BrokenStream()), ErrorCode.AI_UNAVAILABLE),
    ],
    ids=["rate-limit", "quota-exhausted", "bad-key", "server-error", "broken-mid-stream"],
)
def test_model_call_errors_turn_openai_errors_into_service_errors(handler, code):
    with pytest.raises(ServiceError) as caught:
        ask(fake_openai(handler))

    assert caught.value.code is code


def test_model_call_gives_up_when_only_keepalives_arrive():
    started = time.monotonic()

    with pytest.raises(ServiceError) as caught:
        ask(fake_openai(stream_of(StalledStream()), stream_chunk_timeout=0.2))

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert time.monotonic() - started < 0.9


@pytest.mark.parametrize(
    "handler",
    [
        streamed(""),
        streamed("", refusal="I can't help with that."),
        streamed("", finish_reason="content_filter"),
    ],
    ids=["empty", "refusal", "content-filter"],
)
def test_model_call_leaves_empty_reply_to_caller(handler):
    reply, pieces = ask(fake_openai(handler))

    assert (reply.text, pieces) == ("", [])


def test_warn_if_cut_warns_when_reply_is_cut_at_max_tokens(caplog):
    reply, pieces = ask(fake_openai(streamed("N+1은 ", "반복", finish_reason="length")))

    with caplog.at_level(logging.WARNING):
        warn_if_cut(reply)

    assert pieces == ["N+1은 ", "반복"]
    assert "chat_max_tokens" in caplog.text


def test_warn_if_cut_stays_quiet_for_finished_reply(caplog):
    reply, _ = ask(fake_openai(streamed("답")))

    with caplog.at_level(logging.WARNING):
        warn_if_cut(reply)

    assert caplog.text == ""
