"""미들웨어 테스트가 함께 쓰는 그래프 실행 도구."""

import asyncio
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import pytest
from fakes import SpyChatModel
from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage
from langchain_core.tools import BaseTool


@dataclass
class AgentRun:
    """그래프 한 번 실행의 결과: 미들웨어가 스트림에 넣은 값과 마지막 상태의 메시지."""

    events: list[object]
    messages: list[BaseMessage]

    @property
    def tool_answers(self) -> list[ToolMessage]:
        return [message for message in self.messages if isinstance(message, ToolMessage)]


RunAgent = Callable[
    [SpyChatModel, Sequence[BaseTool], Sequence[AgentMiddleware[Any, Any, Any]]], AgentRun
]


@pytest.fixture
def run_agent() -> RunAgent:
    """미들웨어를 건 `create_agent` 그래프를 "질문" 하나로 돌린다."""

    def run(
        model: SpyChatModel,
        tools: Sequence[BaseTool],
        middleware: Sequence[AgentMiddleware[Any, Any, Any]],
    ) -> AgentRun:
        graph = create_agent(model, list(tools), middleware=list(middleware))

        async def collect() -> AgentRun:
            result = AgentRun(events=[], messages=[])
            async for mode, payload in graph.astream(
                {"messages": [HumanMessage("질문")]}, stream_mode=["custom", "values"]
            ):
                if mode == "custom":
                    result.events.append(payload)
                else:
                    result.messages = payload["messages"]
            return result

        return asyncio.run(collect())

    return run
