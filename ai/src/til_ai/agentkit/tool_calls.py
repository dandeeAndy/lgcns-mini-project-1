"""모델의 Tool 요청 가운데 실행할 수 없는 것에 답하는 부품.

OpenAI는 Tool 요청이 든 응답 뒤에 요청마다 답(tool 메시지)이 없으면 다음 호출을 거절한다.
그래서 실행할 수 없는 요청에도 오류를 적은 ToolMessage로 답해, 모델이 고쳐 다시 요청하게 한다.
"""

import logging
from collections.abc import Mapping

from langchain_core.messages import InvalidToolCall, ToolCall, ToolMessage
from langchain_core.tools import BaseTool
from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)


def check_tool_call(call: ToolCall, tools: Mapping[str, BaseTool]) -> ToolMessage | None:
    """실행할 수 없는 요청이면 오류 답을, 실행할 수 있으면 None을 돌려준다.

    없는 Tool과 스키마에 맞지 않는 인자를 실행하기 전에 걸러 낸다. Tool 안에서 난 검증 오류는
    인자 탓이 아니므로 여기서 다루지 않는다.
    """
    tool = tools.get(call["name"])
    if tool is None:
        logger.warning("모델이 없는 Tool을 요청했습니다: %s", call["name"])
        return _error_message(call["id"], f"{call['name']}라는 Tool은 없습니다.")
    schema = tool.tool_call_schema
    if not (isinstance(schema, type) and issubclass(schema, BaseModel)):
        return None
    try:
        schema.model_validate(call["args"])
    except ValidationError as exc:
        fields = ", ".join(".".join(map(str, error["loc"])) for error in exc.errors()) or "-"
        logger.warning("모델이 맞지 않는 Tool 인자를 보냈습니다: %s (%s)", call["name"], fields)
        return _error_message(
            call["id"],
            f"{call['name']}의 인자가 맞지 않습니다({fields}). 인자를 고쳐 다시 요청하세요.",
        )
    return None


def reject_tool_call(call: InvalidToolCall) -> ToolMessage:
    """인자를 JSON으로 읽지 못한 Tool 요청에 오류로 답한다."""
    logger.warning("모델이 읽을 수 없는 Tool 인자를 보냈습니다: %s", call["name"])
    return _error_message(
        call["id"], f"{call['name']}의 인자를 읽지 못했습니다. 인자를 JSON으로 다시 요청하세요."
    )


def _error_message(tool_call_id: str | None, text: str) -> ToolMessage:
    return ToolMessage(content=text, tool_call_id=tool_call_id or "", status="error")
