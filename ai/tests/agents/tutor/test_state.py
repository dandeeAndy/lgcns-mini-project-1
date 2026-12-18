import asyncio
from datetime import date
from typing import Any

from fakes import SpyChatModel
from langchain.agents import create_agent
from langchain.tools import ToolRuntime
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.tools import BaseTool, tool
from langgraph.types import Command

from til_ai.agents.tutor.schemas import Source
from til_ai.agents.tutor.state import TutorState


def source_tool(name: str, post_id: int, delay: float) -> BaseTool:
    """`delay`초 뒤에 글 `post_id`를 출처로 더하는 Tool."""

    @tool(name)
    async def add_source(*, runtime: ToolRuntime) -> Command[Any]:
        """출처 하나를 더한다."""
        await asyncio.sleep(delay)
        answer = ToolMessage(name, tool_call_id=runtime.tool_call_id)
        found = Source(post_id=post_id, title=name, study_date=date(2026, 12, 3))
        return Command(update={"messages": [answer], "sources": [found]})

    return add_source


def test_sources_from_one_reply_are_merged_in_tool_call_order():
    model = SpyChatModel(
        replies=[
            [
                {"name": "slow", "args": {}, "id": "call_1"},
                {"name": "fast", "args": {}, "id": "call_2"},
            ],
            ["답"],
        ]
    )
    graph = create_agent(
        model,
        [source_tool("slow", 1, delay=0.05), source_tool("fast", 2, delay=0.0)],
        state_schema=TutorState,
    )

    final = asyncio.run(graph.ainvoke({"messages": [HumanMessage("질문")]}))

    assert [found.post_id for found in final["sources"]] == [1, 2]
