from typing import Any

from fakes import SpyChatModel
from langchain_core.tools import tool

from til_ai.agentkit.middleware.progress import ProgressMiddleware

MODEL_EVENT = "모델"


@tool
async def lookup(word: str) -> str:
    """낱말의 뜻을 찾는다."""
    return f"{word}의 뜻"


def call(name: str, args: Any, call_id: str = "call_1") -> dict[str, Any]:
    return {"name": name, "args": args, "id": call_id}


def test_progress_sends_event_before_every_model_call(run_agent):
    model = SpyChatModel(replies=[[call("lookup", {"word": "N+1"})], ["답"]])

    run = run_agent(model, [lookup], [ProgressMiddleware(model_call_event=MODEL_EVENT)])

    assert run.events == [MODEL_EVENT, MODEL_EVENT]
    assert [answer.content for answer in run.tool_answers] == ["N+1의 뜻"]
