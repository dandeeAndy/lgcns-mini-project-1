import logging
from collections.abc import Iterator, Sequence
from contextlib import contextmanager

import openai
from langchain_core.embeddings import Embeddings
from langchain_openai import OpenAIEmbeddings

from til_ai.config import Settings, require_openai_api_key
from til_ai.errors import RATE_LIMITED_MESSAGE, UNAVAILABLE_MESSAGE, ErrorCode, ServiceError

logger = logging.getLogger(__name__)


def build_embeddings(settings: Settings) -> OpenAIEmbeddings:
    return OpenAIEmbeddings(
        model=settings.embedding_model,
        dimensions=settings.embedding_dimensions,
        api_key=require_openai_api_key(settings),
        timeout=settings.embedding_timeout_seconds,
        max_retries=settings.embedding_max_retries,
        check_embedding_ctx_length=False,
        http_async_client=openai.DefaultAsyncHttpxClient(),
    )


async def close_embeddings(embeddings: OpenAIEmbeddings) -> None:
    if embeddings.http_async_client is not None:
        await embeddings.http_async_client.aclose()


async def embed_texts(embeddings: Embeddings, texts: Sequence[str]) -> list[list[float]]:
    with embedding_errors():
        return await embeddings.aembed_documents(list(texts))


async def embed_query(embeddings: Embeddings, text: str) -> list[float]:
    with embedding_errors():
        return await embeddings.aembed_query(text)


@contextmanager
def embedding_errors() -> Iterator[None]:
    """감싼 코드에서 나온 openai 예외를 ServiceError로 바꾼다.

    OpenAIEmbeddings는 채팅 모델과 달리 openai 예외를 감싸지 않고 그대로 던진다.
    """
    try:
        yield
    except openai.RateLimitError as exc:
        if exc.code == "insufficient_quota":
            _log_openai_error("OpenAI 크레딧 소진", exc)
            raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE) from exc
        _log_openai_error("OpenAI 임베딩 호출 한도 초과", exc)
        raise ServiceError(ErrorCode.AI_RATE_LIMITED, RATE_LIMITED_MESSAGE) from exc
    except openai.OpenAIError as exc:
        _log_openai_error("OpenAI 임베딩 호출 실패", exc)
        raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE) from exc


def _log_openai_error(summary: str, exc: openai.OpenAIError) -> None:
    logger.warning(
        "%s: %s (status=%s, request_id=%s)",
        summary,
        type(exc).__name__,
        getattr(exc, "status_code", None),
        getattr(exc, "request_id", None),
    )
