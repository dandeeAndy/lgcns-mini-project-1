"""모델을 부르거나 Tool을 실행하기 직전에 진행 표시를 그래프 스트림으로 내보내는 미들웨어."""

from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from langchain.agents.middleware import (
    AgentMiddleware,
    ModelRequest,
    ModelResponse,
    ToolCallRequest,
)
from langchain_core.messages import ToolMessage
from langgraph.config import get_stream_writer
from langgraph.types import Command


class ProgressMiddleware(AgentMiddleware[Any, Any, Any]):
    """모델을 부르기 직전에 `model_call_event`를, Tool을 실행하기 직전에
    `tool_call_events`의 그 Tool 값을 그래프 스트림의 custom 값으로 내보낸다.

    `tool_call_events`에 없는 Tool은 진행 표시 없이 실행한다.
    """

    def __init__(self, *, model_call_event: object, tool_call_events: Mapping[str, object]) -> None:
        super().__init__()
        self.model_call_event = model_call_event
        self.tool_call_events = dict(tool_call_events)

    async def awrap_model_call(
        self,
        request: ModelRequest[Any],
        handler: Callable[[ModelRequest[Any]], Awaitable[ModelResponse[Any]]],
    ) -> ModelResponse[Any]:
        get_stream_writer()(self.model_call_event)
        return await handler(request)

    async def awrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], Awaitable[ToolMessage | Command[Any]]],
    ) -> ToolMessage | Command[Any]:
        event = self.tool_call_events.get(request.tool_call["name"])
        if event is not None:
            get_stream_writer()(event)
        return await handler(request)
