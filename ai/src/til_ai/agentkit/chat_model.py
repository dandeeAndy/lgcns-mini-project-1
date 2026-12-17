import logging
from collections.abc import AsyncIterator, Sequence
from typing import cast

from langchain_core.exceptions import ModelError, ModelRateLimitError
from langchain_core.language_models import LanguageModelInput
from langchain_core.messages import AIMessageChunk, BaseMessage
from langchain_core.runnables import Runnable, RunnableConfig
from langchain_openai import ChatOpenAI

from til_ai.config import Settings, require_openai_api_key
from til_ai.errors import RATE_LIMITED_MESSAGE, UNAVAILABLE_MESSAGE, ErrorCode, ServiceError

logger = logging.getLogger(__name__)


def build_chat_model(settings: Settings) -> ChatOpenAI:
    return ChatOpenAI(
        model=settings.chat_model,
        temperature=settings.chat_temperature,
        max_tokens=settings.chat_max_tokens,
        timeout=settings.chat_timeout_seconds,
        max_retries=settings.chat_max_retries,
        stream_chunk_timeout=settings.chat_stream_chunk_timeout_seconds,
        stream_usage=True,
        api_key=require_openai_api_key(settings),
    )


async def close_chat_model(model: ChatOpenAI) -> None:
    if model.root_async_client is not None:
        await model.root_async_client.close()


async def stream_model_call(
    model: Runnable[LanguageModelInput, BaseMessage],
    messages: Sequence[BaseMessage],
    *,
    config: RunnableConfig | None = None,
) -> AsyncIterator[AIMessageChunk]:
    """모델을 한 차례 불러 스트림 조각을 받은 그대로 내보낸다.

    글이 없는 조각(Tool 요청만 담긴 응답 등)도 그대로 내보낸다. 빈 답인지는 부른 쪽이 판단한다.
    OpenAI 실패와 조각 사이 시간 초과는 ServiceError로 바꾼다.
    """
    finish_reason = None
    try:
        async for chunk in model.astream(list(messages), config=config):
            finish_reason = chunk.response_metadata.get("normalized_finish_reason", finish_reason)
            yield cast(AIMessageChunk, chunk)
    except ModelRateLimitError as exc:
        if getattr(exc, "code", None) == "insufficient_quota":
            _log_model_error("OpenAI 크레딧 소진", exc)
            raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE) from exc
        _log_model_error("OpenAI 호출 한도 초과", exc)
        raise ServiceError(ErrorCode.AI_RATE_LIMITED, RATE_LIMITED_MESSAGE) from exc
    except ModelError as exc:
        _log_model_error("OpenAI 호출 실패", exc)
        raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE) from exc
    except TimeoutError as exc:
        logger.warning(
            "OpenAI 스트림 시간 초과: %s (받은 조각 %s개)",
            type(exc).__name__,
            getattr(exc, "chunks_received", None),
        )
        raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE) from exc
    if finish_reason == "length":
        logger.warning("답이 최대 토큰 수(chat_max_tokens)에서 잘렸습니다.")


def _log_model_error(summary: str, exc: ModelError) -> None:
    logger.warning(
        "%s: %s (status=%s, request_id=%s)",
        summary,
        type(exc).__name__,
        getattr(exc, "status_code", None),
        getattr(exc, "request_id", None),
    )
