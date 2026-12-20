"""모델 호출 횟수를 묶고, 마지막 호출에서는 Tool 없이 답하게 하는 미들웨어."""

import logging
from collections.abc import Awaitable, Callable
from typing import Annotated, Any, NotRequired

from langchain.agents.middleware import (
    AgentMiddleware,
    AgentState,
    ExtendedModelResponse,
    ModelRequest,
    ModelResponse,
    hook_config,
)
from langchain.agents.middleware.types import PrivateStateAttr
from langgraph.channels.untracked_value import UntrackedValue
from langgraph.runtime import Runtime
from langgraph.types import Command

logger = logging.getLogger(__name__)


class ModelCallBudgetState(AgentState[Any]):
    model_calls: NotRequired[Annotated[int, UntrackedValue, PrivateStateAttr]]
    """이번 실행에서 모델을 부른 횟수."""


class ModelCallBudgetMiddleware(AgentMiddleware[ModelCallBudgetState, Any, Any]):
    """모델을 `max_model_calls`번까지만 부른다.

    마지막 호출은 Tool을 끄고 부르고, 그 답에 Tool 요청이 섞여도 실행하지 않고 끝낸다.
    다른 미들웨어가 마지막 호출 뒤에 모델로 되돌려 보내도 더 부르지 않고 끝낸다.
    """

    state_schema = ModelCallBudgetState

    def __init__(self, *, max_model_calls: int) -> None:
        super().__init__()
        if max_model_calls < 2:
            raise ValueError("max_model_calls는 2 이상이어야 합니다.")
        self.max_model_calls = max_model_calls

    @hook_config(can_jump_to=["end"])
    async def abefore_model(
        self, state: ModelCallBudgetState, runtime: Runtime[Any]
    ) -> dict[str, Any] | None:
        if state.get("model_calls", 0) >= self.max_model_calls:
            return {"jump_to": "end"}
        return None

    async def awrap_model_call(
        self,
        request: ModelRequest[Any],
        handler: Callable[[ModelRequest[Any]], Awaitable[ModelResponse[Any]]],
    ) -> ExtendedModelResponse[Any]:
        cnt_call = request.state.get("model_calls", 0) + 1
        if cnt_call >= self.max_model_calls:
            logger.warning("모델 호출 상한(%s번)에 닿아 Tool 없이 답하게 합니다.", cnt_call)
            request = request.override(tool_choice="none")
        response = await handler(request)
        return ExtendedModelResponse(
            model_response=response, command=Command(update={"model_calls": cnt_call})
        )

    @hook_config(can_jump_to=["end"])
    async def aafter_model(
        self, state: ModelCallBudgetState, runtime: Runtime[Any]
    ) -> dict[str, Any] | None:
        if state.get("model_calls", 0) >= self.max_model_calls:
            return {"jump_to": "end"}
        return None
