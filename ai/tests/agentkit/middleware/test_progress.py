from typing import Any

from fakes import SpyChatModel
from langchain_core.tools import tool

from til_ai.agentkit.middleware.progress import ProgressMiddleware
from til_ai.agentkit.middleware.tool_call_check import ToolCallCheckMiddleware

MODEL_EVENT = "모델"


@tool
async def lookup(word: str) -> str:
    """낱말의 뜻을 찾는다."""
    return f"{word}의 뜻"


@tool
async def today() -> str:
    """오늘 날짜를 읽는다."""
    return "2026-12-18"


def call(name: str, args: Any, call_id: str = "call_1") -> dict[str, Any]:
    return {"name": name, "args": args, "id": call_id}


def progress() -> ProgressMiddleware:
    return ProgressMiddleware(
        model_call_event=MODEL_EVENT, tool_call_events={"lookup": "Tool lookup"}
    )


def test_progress_sends_events_before_model_calls_and_tool_runs(run_agent):
    model = SpyChatModel(replies=[[call("lookup", {"word": "N+1"})], ["답"]])

    run = run_agent(model, [lookup], [progress()])

    assert run.events == [MODEL_EVENT, "Tool lookup", MODEL_EVENT]


def test_progress_runs_tool_without_event_when_none_is_given(run_agent):
    model = SpyChatModel(replies=[[call("today", {})], ["답"]])

    run = run_agent(model, [lookup, today], [progress()])

    assert run.events == [MODEL_EVENT, MODEL_EVENT]
    assert [answer.content for answer in run.tool_answers] == ["2026-12-18"]


def test_progress_after_tool_call_check_skips_rejected_calls(run_agent):
    model = SpyChatModel(replies=[[call("lookup", {})], ["답"]])

    run = run_agent(model, [lookup], [ToolCallCheckMiddleware(), progress()])

    assert run.events == [MODEL_EVENT, MODEL_EVENT]
