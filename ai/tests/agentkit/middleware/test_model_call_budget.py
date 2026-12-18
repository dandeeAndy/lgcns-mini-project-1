import logging
from typing import Any

import pytest
from fakes import SpyChatModel
from langchain_core.messages import AIMessage
from langchain_core.tools import tool

from til_ai.agentkit.middleware.model_call_budget import ModelCallBudgetMiddleware
from til_ai.agentkit.middleware.tool_call_check import ToolCallCheckMiddleware


@tool
async def lookup(word: str) -> str:
    """낱말의 뜻을 찾는다."""
    return f"{word}의 뜻"


def call(args: Any, call_id: str = "call_1") -> dict[str, Any]:
    return {"name": "lookup", "args": args, "id": call_id}


def test_budget_leaves_tools_on_before_last_call(run_agent):
    model = SpyChatModel(replies=[[call({"word": "N+1"})], ["답"]])

    run = run_agent(model, [lookup], [ModelCallBudgetMiddleware(max_model_calls=4)])

    assert model.tool_choices == [None, None]
    assert run.messages[-1].text == "답"


def test_budget_turns_off_tools_on_last_call_and_ends(run_agent, caplog):
    caplog.set_level(logging.WARNING)
    model = SpyChatModel(replies=[[call({"word": "N+1"})]])

    run = run_agent(model, [lookup], [ModelCallBudgetMiddleware(max_model_calls=2)])

    assert model.tool_choices == [None, "none"]
    assert len(run.tool_answers) == 1
    assert isinstance(run.messages[-1], AIMessage) and run.messages[-1].tool_calls
    assert "상한(2번)" in caplog.text


@pytest.mark.parametrize("budget_first", [True, False], ids=["budget-outer", "budget-inner"])
def test_budget_ends_even_if_other_middleware_sends_back_to_model(run_agent, budget_first):
    model = SpyChatModel(replies=[[call({"word": "N+1"})], [call("낱말은", "call_2")], ["답"]])
    budget = ModelCallBudgetMiddleware(max_model_calls=2)
    check = ToolCallCheckMiddleware()

    run_agent(model, [lookup], [budget, check] if budget_first else [check, budget])

    assert model.tool_choices == [None, "none"]


def test_budget_needs_room_for_a_call_with_tools():
    with pytest.raises(ValueError, match="2 이상"):
        ModelCallBudgetMiddleware(max_model_calls=1)
