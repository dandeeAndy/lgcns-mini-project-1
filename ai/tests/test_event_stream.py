import asyncio
import json
import logging
from collections.abc import AsyncGenerator

import pytest
from fastapi.sse import ServerSentEvent

from til_ai.agents.tutor.schemas import Delta, Done, Progress, TutorEvent
from til_ai.api.event_stream import server_sent_events
from til_ai.errors import ErrorCode, ServiceError

UNAVAILABLE = {"code": "AI_UNAVAILABLE", "message": "AI 서비스가 지금 응답할 수 없습니다."}


def collect(events: AsyncGenerator[TutorEvent, None]) -> list[tuple[str, dict]]:
    async def run() -> list[ServerSentEvent]:
        return [sse async for sse in server_sent_events(events)]

    return [(sse.event, json.loads(sse.data.model_dump_json())) for sse in asyncio.run(run())]


async def events_then(*events: TutorEvent, error: BaseException | None = None):
    for event in events:
        yield event
    if error is not None:
        raise error


def test_passes_events_in_order_until_done():
    sent = collect(
        events_then(
            Progress(step="generating", message="답을 만드는 중…"),
            Delta(text="안녕"),
            Done(answer="안녕", sources=[]),
        )
    )

    assert sent == [
        ("progress", {"step": "generating", "message": "답을 만드는 중…"}),
        ("delta", {"text": "안녕"}),
        ("done", {"answer": "안녕", "sources": []}),
    ]


def test_stops_reading_and_closes_agent_stream_after_done():
    closed = []

    async def agent_stream():
        try:
            yield Done(answer="안녕", sources=[])
            yield Delta(text="done 뒤의 조각")
        finally:
            closed.append(True)

    async def read_all() -> tuple[list[str], list[bool]]:
        sent = [sse.event async for sse in server_sent_events(agent_stream())]
        # asyncio.run은 끝날 때 남은 비동기 생성기를 대신 닫으므로, 다 읽은 바로 뒤에 본다.
        return sent, list(closed)

    sent, closed_after_reading = asyncio.run(read_all())

    assert sent == ["done"]
    assert closed_after_reading == [True]


def test_turns_service_error_into_error_event_after_sent_events():
    error = ServiceError(ErrorCode.AI_RATE_LIMITED, "잠시 뒤 다시 시도해 주세요.")

    sent = collect(events_then(Delta(text="앞부분"), error=error))

    assert sent == [
        ("delta", {"text": "앞부분"}),
        ("error", {"code": "AI_RATE_LIMITED", "message": "잠시 뒤 다시 시도해 주세요."}),
    ]


def test_hides_error_codes_that_belong_before_the_stream(caplog):
    error = ServiceError(ErrorCode.QUESTION_TOO_LONG, "질문이 깁니다.")

    with caplog.at_level(logging.ERROR):
        sent = collect(events_then(error=error))

    assert sent == [("error", UNAVAILABLE)]
    assert "QUESTION_TOO_LONG" in caplog.text


def test_turns_unexpected_error_into_unavailable_without_logging_its_message(caplog):
    with caplog.at_level(logging.ERROR):
        sent = collect(events_then(error=RuntimeError("사용자 질문이 담긴 메시지")))

    assert sent == [("error", UNAVAILABLE)]
    assert "RuntimeError" in caplog.text
    assert "사용자 질문" not in caplog.text


def test_reports_unavailable_when_stream_ends_without_done(caplog):
    with caplog.at_level(logging.ERROR):
        sent = collect(events_then(Delta(text="앞부분")))

    assert sent == [("delta", {"text": "앞부분"}), ("error", UNAVAILABLE)]
    assert "done 없이" in caplog.text


def test_does_not_swallow_cancellation():
    with pytest.raises(asyncio.CancelledError):
        collect(events_then(error=asyncio.CancelledError()))
