from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.sse import EventSourceResponse, ServerSentEvent

from til_ai.agents.tutor import agent as tutor
from til_ai.agents.tutor.schemas import ChatRequest, TutorEvent
from til_ai.api.dependencies import AppSettingsDep, NowDep, TutorGraphDep
from til_ai.api.event_stream import server_sent_events

router = APIRouter(prefix="/chat", tags=["chat"])


async def start_tutor(
    body: ChatRequest,
    graph: TutorGraphDep,
    settings: AppSettingsDep,
    now: NowDep,
) -> AsyncGenerator[TutorEvent, None]:
    return tutor.run(body, graph=graph, settings=settings, now=now)


@router.post("", response_class=EventSourceResponse)
async def chat(
    events: Annotated[AsyncGenerator[TutorEvent, None], Depends(start_tutor)],
) -> AsyncGenerator[ServerSentEvent, None]:
    async for event in server_sent_events(events):
        yield event
