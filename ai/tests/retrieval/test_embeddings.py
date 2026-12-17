import asyncio
import json
import logging
from collections.abc import Callable

import httpx
import pytest
from langchain_openai import OpenAIEmbeddings
from pydantic import SecretStr

from til_ai.config import Settings
from til_ai.errors import ErrorCode, ServiceError
from til_ai.retrieval.embeddings import build_embeddings, close_embeddings, embed_texts

Handler = Callable[[httpx.Request], httpx.Response]

SECRET_TEXT = "[내 TIL / 2026-12-03]\n비밀번호는 절대 여기 적지 않는다"


def fake_openai(handler: Handler) -> OpenAIEmbeddings:
    return OpenAIEmbeddings(
        model="text-embedding-3-small",
        dimensions=2,
        api_key=SecretStr("sk-test"),
        max_retries=0,
        check_embedding_ctx_length=False,
        http_async_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )


def vectors(request: httpx.Request) -> httpx.Response:
    texts = json.loads(request.content)["input"]
    return httpx.Response(
        200,
        json={
            "object": "list",
            "data": [
                {"object": "embedding", "index": i, "embedding": [float(i), 0.5]}
                for i in range(len(texts))
            ],
            "model": "text-embedding-3-small",
            "usage": {"prompt_tokens": 1, "total_tokens": 1},
        },
    )


def error(status: int, code: str | None = None) -> Handler:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"error": {"message": SECRET_TEXT, "code": code}})

    return handler


def timeout(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("fake", request=request)


def test_build_embeddings_uses_settings_and_skips_token_counting():
    settings = Settings(_env_file=None, openai_api_key=SecretStr("sk-test"))

    embeddings = build_embeddings(settings)

    assert embeddings.model == "text-embedding-3-small"
    assert embeddings.dimensions == 1536
    assert embeddings.request_timeout == 5.0
    assert embeddings.max_retries == 1
    assert embeddings.check_embedding_ctx_length is False


def test_build_embeddings_rejects_empty_api_key():
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        build_embeddings(Settings(_env_file=None, openai_api_key=""))


def test_close_embeddings_closes_http_client():
    embeddings = build_embeddings(Settings(_env_file=None, openai_api_key="sk-test"))

    asyncio.run(close_embeddings(embeddings))

    assert embeddings.http_async_client.is_closed


def test_embed_texts_sends_raw_texts_and_returns_vectors_in_order():
    sent = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content))
        return vectors(request)

    result = asyncio.run(embed_texts(fake_openai(handler), ["첫 조각", "둘째 조각"]))

    assert result == [[0.0, 0.5], [1.0, 0.5]]
    assert sent[0]["input"] == ["첫 조각", "둘째 조각"]
    assert (sent[0]["model"], sent[0]["dimensions"]) == ("text-embedding-3-small", 2)


@pytest.mark.parametrize(
    ("handler", "expected"),
    [
        (error(429, "rate_limit_exceeded"), ErrorCode.AI_RATE_LIMITED),
        (error(429, "insufficient_quota"), ErrorCode.AI_UNAVAILABLE),
        (error(500), ErrorCode.AI_UNAVAILABLE),
        (error(401, "invalid_api_key"), ErrorCode.AI_UNAVAILABLE),
        (timeout, ErrorCode.AI_UNAVAILABLE),
    ],
    ids=["rate-limited", "out-of-credit", "server-error", "bad-key", "timeout"],
)
def test_embed_texts_turns_openai_errors_into_service_errors(handler, expected, caplog):
    caplog.set_level(logging.WARNING)

    with pytest.raises(ServiceError) as caught:
        asyncio.run(embed_texts(fake_openai(handler), [SECRET_TEXT]))

    assert caught.value.code is expected
    assert caplog.records
    assert "비밀번호" not in caplog.text
