"""모델을 부르기 직전에 진행 표시를 그래프 스트림으로 내보내는 미들웨어."""

from collections.abc import Awaitable, Callable
from typing import Any

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langgraph.config import get_stream_writer


class ProgressMiddleware(AgentMiddleware[Any, Any, Any]):
    """모델을 부르기 직전에 `model_call_event`를 그래프 스트림의 custom 값으로 내보낸다.

    Tool의 진행 표시는 이 미들웨어가 아니라 각 Tool이 `runtime.stream_writer`로 내보낸다.
    """

    def __init__(self, *, model_call_event: object) -> None:
        super().__init__()
        self.model_call_event = model_call_event

    async def awrap_model_call(
        self,
        request: ModelRequest[Any],
        handler: Callable[[ModelRequest[Any]], Awaitable[ModelResponse[Any]]],
    ) -> ModelResponse[Any]:
        get_stream_writer()(self.model_call_event)
        return await handler(request)
