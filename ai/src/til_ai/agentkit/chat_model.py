import asyncio
import logging
from collections.abc import Sequence

from langchain_core.exceptions import ModelError, ModelRateLimitError
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_openai import ChatOpenAI

from til_ai.config import Settings
from til_ai.errors import ErrorCode, ServiceError

logger = logging.getLogger(__name__)

UNAVAILABLE_MESSAGE = "AI 서비스가 지금 응답할 수 없습니다."


def build_chat_model(settings: Settings) -> ChatOpenAI:
    if not settings.openai_api_key.get_secret_value():
        raise RuntimeError("OPENAI_API_KEY가 비어 있습니다. 루트 .env에 키를 넣어 주세요.")
    return ChatOpenAI(
        model=settings.chat_model,
        temperature=settings.chat_temperature,
        max_tokens=settings.chat_max_tokens,
        timeout=settings.chat_timeout_seconds,
        max_retries=settings.chat_max_retries,
        api_key=settings.openai_api_key,
    )


async def close_chat_model(model: ChatOpenAI) -> None:
    if model.root_async_client is not None:
        await model.root_async_client.close()


async def generate_answer(
    *,
    model: BaseChatModel,
    messages: Sequence[BaseMessage],
    deadline_seconds: float,
) -> str:
    try:
        async with asyncio.timeout(deadline_seconds):
            reply = await model.ainvoke(list(messages))
    except TimeoutError as exc:
        logger.warning("OpenAI 응답이 %s초 안에 오지 않았습니다.", deadline_seconds)
        raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE) from exc
    except ModelRateLimitError as exc:
        if getattr(exc, "code", None) == "insufficient_quota":
            _log_model_error("OpenAI 크레딧 소진", exc)
            raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE) from exc
        _log_model_error("OpenAI 호출 한도 초과", exc)
        raise ServiceError(
            ErrorCode.AI_RATE_LIMITED, "OpenAI 호출 한도를 넘었습니다. 잠시 뒤 다시 시도해 주세요."
        ) from exc
    except ModelError as exc:
        _log_model_error("OpenAI 호출 실패", exc)
        raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE) from exc
    return reply.text


def _log_model_error(summary: str, exc: ModelError) -> None:
    logger.warning(
        "%s: %s (status=%s, request_id=%s)",
        summary,
        type(exc).__name__,
        getattr(exc, "status_code", None),
        getattr(exc, "request_id", None),
    )
