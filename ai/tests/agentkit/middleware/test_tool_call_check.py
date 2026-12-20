import asyncio
import logging
from typing import Any

import pytest
from fakes import SpyChatModel
from langchain_core.messages.tool import invalid_tool_call
from langchain_core.messages.tool import tool_call as make_tool_call
from langchain_core.tools import BaseTool, tool
from pydantic import BaseModel

from til_ai.agentkit.middleware.tool_call_check import (
    ToolCallCheckMiddleware,
    check_tool_call,
    reject_tool_call,
)
from til_ai.errors import UNAVAILABLE_MESSAGE, ErrorCode, ServiceError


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
    return check_tool_call(make_tool_call(name=name, args=args, id="call_1"), TOOLS.get(name))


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

    assert check_tool_call(call, broken_row) is None
    with pytest.raises(ValueError, match="count"):
        asyncio.run(broken_row.ainvoke(call))


def test_reject_tool_call_answers_unreadable_arguments_with_error():
    call = invalid_tool_call(name="double", args='{"number": 2', id="call_2", error=None)

    message = reject_tool_call(call)

    assert (message.tool_call_id, message.status) == ("call_2", "error")
    assert "double" in message.content


@tool
async def lookup(word: str) -> str:
    """낱말의 뜻을 찾는다."""
    return f"{word}의 뜻"


@tool
async def offline() -> str:
    """연결이 끊긴 저장소를 읽는다."""
    raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE)


@tool
async def broken_lookup() -> int:
    """DB 행을 잘못 읽는 Tool."""
    return Count(count="많이").count  # type: ignore[arg-type]


AGENT_TOOLS: list[BaseTool] = [lookup, offline, broken_lookup]


def spy(*replies: list[Any]) -> SpyChatModel:
    return SpyChatModel(replies=list(replies))


def request(name: str, args: Any, call_id: str = "call_1") -> dict[str, Any]:
    return {"name": name, "args": args, "id": call_id}


def test_middleware_answers_unknown_tool_and_bad_arguments_without_running_them(run_agent):
    model = spy([request("delete_everything", {}), request("lookup", {}, "call_2")], ["답"])

    run = run_agent(model, AGENT_TOOLS, [ToolCallCheckMiddleware()])

    answers = run.tool_answers
    assert [(answer.tool_call_id, answer.status) for answer in answers] == [
        ("call_1", "error"),
        ("call_2", "error"),
    ]
    assert "delete_everything" in answers[0].content
    assert "word" in answers[1].content
    assert run.messages[-1].text == "답"


def test_middleware_answers_unreadable_arguments_and_calls_model_again(run_agent):
    model = spy([request("lookup", "낱말은 N+1")], ["답"])

    run = run_agent(model, AGENT_TOOLS, [ToolCallCheckMiddleware()])

    [answer] = run.tool_answers
    assert (answer.tool_call_id, answer.status) == ("call_1", "error")
    assert "JSON" in answer.content
    assert len(model.received) == 2
    assert run.messages[-1].text == "답"


def test_middleware_runs_readable_calls_next_to_unreadable_ones(run_agent):
    model = spy([request("lookup", {"word": "N+1"}), request("lookup", "낱말은", "call_2")], ["답"])

    run = run_agent(model, AGENT_TOOLS, [ToolCallCheckMiddleware()])

    answers = {answer.tool_call_id: answer for answer in run.tool_answers}
    assert (answers["call_1"].status, answers["call_1"].content) == ("success", "N+1의 뜻")
    assert answers["call_2"].status == "error"
    assert "JSON" in answers["call_2"].content


def test_middleware_raises_validation_error_inside_tool_as_service_error(run_agent, caplog):
    caplog.set_level(logging.WARNING)
    model = spy([request("broken_lookup", {})], ["답"])

    with pytest.raises(ServiceError) as caught:
        run_agent(model, AGENT_TOOLS, [ToolCallCheckMiddleware()])

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert len(model.received) == 1
    assert "broken_lookup" in caplog.text
    assert "많이" not in caplog.text


def test_middleware_lets_exceptions_inside_tool_through(run_agent):
    model = spy([request("offline", {})], ["답"])

    with pytest.raises(ServiceError) as caught:
        run_agent(model, AGENT_TOOLS, [ToolCallCheckMiddleware()])

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert len(model.received) == 1
