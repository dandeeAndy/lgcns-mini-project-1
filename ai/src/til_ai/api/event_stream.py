import logging
import traceback
from collections.abc import AsyncGenerator
from contextlib import aclosing
from typing import ClassVar, Protocol

from fastapi.sse import ServerSentEvent

from til_ai.api.exception_handlers import UNEXPECTED_ERROR_MESSAGE, ErrorBody
from til_ai.errors import ErrorCode, ServiceError

logger = logging.getLogger(__name__)

STREAM_ERROR_CODES = frozenset({ErrorCode.AI_RATE_LIMITED, ErrorCode.AI_UNAVAILABLE})


class StreamEvent(Protocol):
    event: ClassVar[str]


async def server_sent_events(
    events: AsyncGenerator[StreamEvent, None],
) -> AsyncGenerator[ServerSentEvent, None]:
    """에이전트 이벤트를 SSE로 바꾸고, 스트림이 `done`이나 `error` 하나로 끝나게 한다."""
    async with aclosing(events):
        try:
            async for event in events:
                yield ServerSentEvent(event=event.event, data=event)
                if event.event == "done":
                    return
        except ServiceError as exc:
            yield _service_error_event(exc)
            return
        except Exception as exc:
            logger.error(
                "답 스트림에서 처리하지 못한 예외가 났습니다: %s\n%s",
                type(exc).__name__,
                "".join(traceback.format_tb(exc.__traceback__)),
            )
            yield _unavailable_event()
            return
    logger.error("답 스트림이 done 없이 끝났습니다.")
    yield _unavailable_event()


def _service_error_event(exc: ServiceError) -> ServerSentEvent:
    if exc.code in STREAM_ERROR_CODES:
        return _error_event(exc.code, exc.message)
    logger.error("스트림 안에서 보낼 수 없는 오류 코드입니다: %s", exc.code)
    return _unavailable_event()


def _unavailable_event() -> ServerSentEvent:
    return _error_event(ErrorCode.AI_UNAVAILABLE, UNEXPECTED_ERROR_MESSAGE)


def _error_event(code: ErrorCode, message: str) -> ServerSentEvent:
    return ServerSentEvent(event="error", data=ErrorBody(code=code, message=message))
