"""모델의 Tool 요청 가운데 실행할 수 없는 것에 오류로 답하는 미들웨어.

OpenAI는 Tool 요청이 든 응답 뒤에 요청마다 답(tool 메시지)이 없으면 다음 호출을 거절한다.
그래서 실행할 수 없는 요청에도 오류를 적은 ToolMessage로 답해, 모델이 고쳐 다시 요청하게 한다.
"""

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from langchain.agents.middleware import AgentMiddleware, AgentState, ToolCallRequest, hook_config
from langchain_core.messages import AIMessage, InvalidToolCall, ToolCall, ToolMessage
from langchain_core.tools import BaseTool
from langgraph.runtime import Runtime
from langgraph.types import Command
from pydantic import BaseModel, ValidationError

from til_ai.errors import UNAVAILABLE_MESSAGE, ErrorCode, ServiceError

logger = logging.getLogger(__name__)


class ToolCallCheckMiddleware(AgentMiddleware[AgentState[Any], Any, Any]):
    """실행할 수 없는 Tool 요청은 실행하지 않고 오류로 답해, 모델이 다시 고르게 한다.

    실행할 수 없는 요청은 없는 Tool, 스키마에 맞지 않는 인자, JSON으로 읽지 못한 인자다.
    읽지 못한 요청만 있는 답이면 모델을 다시 부른다. Tool 안에서 난 예외는 그대로 올리고,
    Tool 안에서 난 검증 오류도 인자 탓이 아니므로 ServiceError로 올린다.
    """

    @hook_config(can_jump_to=["model"])
    async def aafter_model(
        self, state: AgentState[Any], runtime: Runtime[Any]
    ) -> dict[str, Any] | None:
        reply = state["messages"][-1]
        if not (isinstance(reply, AIMessage) and reply.invalid_tool_calls):
            return None
        update: dict[str, Any] = {
            "messages": [reject_tool_call(call) for call in reply.invalid_tool_calls]
        }
        if not reply.tool_calls:
            update["jump_to"] = "model"
        return update

    async def awrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], Awaitable[ToolMessage | Command[Any]]],
    ) -> ToolMessage | Command[Any]:
        call = request.tool_call
        rejected = check_tool_call(call, request.tool)
        if rejected is not None:
            return rejected
        result = await handler(request)
        if isinstance(result, ToolMessage) and result.status == "error":
            # 인자는 위에서 검사했으므로, 실행기가 돌려준 오류 답은 Tool 안에서 난 검증 오류다.
            logger.warning("Tool 안에서 검증 오류가 났습니다: %s", call["name"])
            raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE)
        return result


def check_tool_call(call: ToolCall, tool: BaseTool | None) -> ToolMessage | None:
    """실행할 수 없는 요청이면 오류 답을, 실행할 수 있으면 None을 돌려준다.

    `tool`은 요청한 이름의 Tool이고, 그런 Tool이 없으면 None이다. 없는 Tool과 스키마에 맞지 않는
    인자를 실행하기 전에 걸러 낸다. Tool 안에서 난 검증 오류는 인자 탓이 아니므로 여기서 다루지
    않는다.
    """
    if tool is None:
        logger.warning("모델이 없는 Tool을 요청했습니다: %s", call["name"])
        return _error_message(call, f"{call['name']}라는 Tool은 없습니다.")
    schema = tool.tool_call_schema
    if not (isinstance(schema, type) and issubclass(schema, BaseModel)):
        return None
    try:
        schema.model_validate(call["args"])
    except ValidationError as exc:
        fields = ", ".join(".".join(map(str, error["loc"])) for error in exc.errors()) or "-"
        logger.warning("모델이 맞지 않는 Tool 인자를 보냈습니다: %s (%s)", call["name"], fields)
        return _error_message(
            call,
            f"{call['name']}의 인자가 맞지 않습니다({fields}). 인자를 고쳐 다시 요청하세요.",
        )
    return None


def reject_tool_call(call: InvalidToolCall) -> ToolMessage:
    """인자를 JSON으로 읽지 못한 Tool 요청에 오류로 답한다."""
    logger.warning("모델이 읽을 수 없는 Tool 인자를 보냈습니다: %s", call["name"])
    return _error_message(
        call, f"{call['name']}의 인자를 읽지 못했습니다. 인자를 JSON으로 다시 요청하세요."
    )


def _error_message(call: ToolCall | InvalidToolCall, text: str) -> ToolMessage:
    return ToolMessage(
        content=text, name=call["name"], tool_call_id=call["id"] or "", status="error"
    )
