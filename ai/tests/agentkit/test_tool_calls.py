import asyncio
import logging

import pytest
from langchain_core.messages.tool import invalid_tool_call
from langchain_core.messages.tool import tool_call as make_tool_call
from langchain_core.tools import BaseTool, tool
from pydantic import BaseModel

from til_ai.agentkit.tool_calls import check_tool_call, reject_tool_call


class Count(BaseModel):
    count: int


@tool
def double(number: int) -> int:
    """숫자를 두 배로 만든다."""
    return number * 2


@tool
def broken_row() -> int:
    """DB 행을 잘못 읽는다."""
    return Count(count="많이").count  # type: ignore[arg-type]


TOOLS: dict[str, BaseTool] = {"double": double, "broken_row": broken_row}


def check(name: str, args: dict):
    return check_tool_call(make_tool_call(name=name, args=args, id="call_1"), TOOLS)


def test_check_tool_call_accepts_known_tool_with_valid_arguments():
    assert check("double", {"number": 21}) is None


def test_check_tool_call_answers_unknown_tool_with_error(caplog):
    caplog.set_level(logging.WARNING)

    message = check("delete_everything", {})

    assert (message.tool_call_id, message.status) == ("call_1", "error")
    assert "delete_everything" in message.content
    assert "delete_everything" in caplog.text


@pytest.mark.parametrize("args", [{}, {"number": "많이"}], ids=["missing", "wrong-type"])
def test_check_tool_call_answers_bad_arguments_without_logging_values(args, caplog):
    caplog.set_level(logging.WARNING)

    message = check("double", args)

    assert (message.tool_call_id, message.status) == ("call_1", "error")
    assert "number" in message.content
    assert "많이" not in caplog.text


def test_check_tool_call_leaves_errors_inside_tool_to_the_tool():
    call = make_tool_call(name="broken_row", args={}, id="call_1")

    assert check_tool_call(call, TOOLS) is None
    with pytest.raises(ValueError, match="count"):
        asyncio.run(broken_row.ainvoke(call))


def test_reject_tool_call_answers_unreadable_arguments_with_error():
    call = invalid_tool_call(name="double", args='{"number": 2', id="call_2", error=None)

    message = reject_tool_call(call)

    assert (message.tool_call_id, message.status) == ("call_2", "error")
    assert "double" in message.content
