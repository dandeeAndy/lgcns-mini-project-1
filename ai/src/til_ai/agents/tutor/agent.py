import logging
from collections.abc import AsyncGenerator, Awaitable, Callable, Mapping, Sequence
from contextlib import aclosing
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, cast
from zoneinfo import ZoneInfo

from langchain.agents import AgentState, create_agent
from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableConfig
from langgraph.graph.state import CompiledStateGraph

from til_ai.agentkit.middleware.model_call_budget import ModelCallBudgetMiddleware
from til_ai.agentkit.middleware.model_errors import ModelErrorMiddleware
from til_ai.agentkit.middleware.progress import ProgressMiddleware
from til_ai.agentkit.middleware.tool_call_check import ToolCallCheckMiddleware
from til_ai.agents.tutor.context import TutorContext
from til_ai.agents.tutor.resources import TutorResources
from til_ai.agents.tutor.schemas import (
    GENERATING,
    ChatRequest,
    ChatTurn,
    Delta,
    Done,
    Source,
    TutorEvent,
)
from til_ai.agents.tutor.state import TutorState
from til_ai.agents.tutor.tools.registry import build_tools
from til_ai.config import Settings, TutorSettings
from til_ai.errors import UNAVAILABLE_MESSAGE, ErrorCode, ServiceError

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).with_name("prompt.md")

TUTOR_PROMPT = PromptTemplate.from_template(PROMPT_PATH.read_text(encoding="utf-8"))

WEEKDAYS = "월화수목금토일"

RUN_NAME = "tutor"
"""질문 하나를 처리한 실행 기록의 이름."""

MODEL_NODE = "model"
"""`create_agent`가 만든 그래프에서 모델을 부르는 노드의 이름."""

TutorGraph = CompiledStateGraph[Any, TutorContext, Any, Any]
"""`build_graph`가 만든 튜터 그래프. 실행할 때 `context`로 `TutorContext`를 받는다."""


def build_graph(model: BaseChatModel, resources: TutorResources, settings: Settings) -> TutorGraph:
    """모든 질문이 함께 쓰는 튜터 그래프를 만든다. 서버가 기동할 때 한 번 부른다.

    그래프와 Tool에는 모델, 저장소, 설정만 들어간다. 질문한 회원과 오늘은 `run()`이 질문마다
    `context`로 넘기고, 시스템 프롬프트는 모델을 부를 때마다 그 오늘로 만든다.
    """
    return create_agent(
        model,
        tools=build_tools(resources, settings),
        middleware=[
            TutorPromptMiddleware(),
            ModelCallBudgetMiddleware(max_model_calls=settings.tutor.max_model_calls),
            ModelErrorMiddleware(),
            ToolCallCheckMiddleware(),
            ProgressMiddleware(model_call_event=GENERATING),
        ],
        state_schema=TutorState,
        context_schema=TutorContext,
    )


def system_prompt(today: date) -> SystemMessage:
    """오늘을 적은 시스템 프롬프트.

    모델이 "이번 주" 같은 기간을 날 수로 바꿀 수 있게 오늘의 요일과 이번 주 월요일을 코드가
    계산해 프롬프트에 적는다.
    """
    return SystemMessage(
        TUTOR_PROMPT.format(
            today=day_text(today),
            week_start=day_text(today - timedelta(days=today.weekday())),
        )
    )


class TutorPromptMiddleware(AgentMiddleware[AgentState[Any], TutorContext, Any]):
    """모델을 부를 때마다 실행 문맥의 오늘로 시스템 프롬프트를 만들어 요청 맨 앞에 둔다."""

    async def awrap_model_call(
        self,
        request: ModelRequest[TutorContext],
        handler: Callable[[ModelRequest[TutorContext]], Awaitable[ModelResponse[Any]]],
    ) -> ModelResponse[Any]:
        prompt = system_prompt(request.runtime.context.today)
        return await handler(request.override(system_message=prompt))


def build_messages(question: str, history: Sequence[ChatTurn]) -> list[BaseMessage]:
    """앞 대화, 질문 순서로 메시지를 만든다. 시스템 프롬프트는 그래프가 앞에 붙인다."""
    return [*(_history_message(turn) for turn in history), HumanMessage(question)]


def day_text(day: date) -> str:
    return f"{day.isoformat()}({WEEKDAYS[day.weekday()]}요일)"


def tutor_today(now: datetime, timezone: str) -> date:
    """`now`를 튜터 시간대의 날짜로 바꾼다. 시간대 없는 시각은 어느 날인지 알 수 없어 거절한다."""
    if now.tzinfo is None:
        raise ValueError("now는 시간대가 있는 시각이어야 합니다.")
    return now.astimezone(ZoneInfo(timezone)).date()


def _history_message(turn: ChatTurn) -> BaseMessage:
    if turn.role == "user":
        return HumanMessage(turn.content)
    return AIMessage(turn.content)


def recent_history(history: Sequence[ChatTurn], limits: TutorSettings) -> list[ChatTurn]:
    """모델이 한 번에 읽을 수 있게 앞 대화를 글자 수 예산 안으로 줄인다.

    오래된 것부터 버리고, 남은 앞 대화가 튜터 답으로 시작하지 않게 한다.
    """
    kept: list[ChatTurn] = []
    chars = 0
    for turn in reversed(history):
        chars += len(turn.content)
        if chars > limits.max_history_chars:
            break
        kept.append(turn)
    kept.reverse()
    while kept and kept[0].role == "assistant":
        kept.pop(0)
    if len(kept) < len(history):
        logger.warning("앞 대화 %s줄 가운데 한도 안의 최근 %s줄만 씁니다.", len(history), len(kept))
    return kept


def run(
    request: ChatRequest,
    *,
    graph: TutorGraph,
    settings: Settings,
    now: datetime,
) -> AsyncGenerator[TutorEvent, None]:
    """질문을 바로 검사하고, 통과하면 `graph`로 만든 답 이벤트 스트림을 돌려준다.

    검사에 실패하면 스트림을 돌려주기 전에 ServiceError를 낸다.
    스트림 안의 실패는 스트림을 읽을 때 ServiceError로 나온다.
    오늘은 `now`로 한 번만 정해 실행 문맥에 넣으므로, 프롬프트와 Tool이 같은 날을 쓴다.
    """
    limit = settings.tutor.max_question_length
    if len(request.question) > limit:
        raise ServiceError(ErrorCode.QUESTION_TOO_LONG, f"질문은 {limit}자 이하로 입력해 주세요.")
    today = tutor_today(now, settings.tutor.timezone)
    history = recent_history(request.history, settings.tutor)
    return _answer(
        graph,
        build_messages(request.question, history),
        TutorContext(member_id=request.member_id, today=today),
    )


async def _answer(
    graph: TutorGraph, messages: list[BaseMessage], context: TutorContext
) -> AsyncGenerator[TutorEvent, None]:
    """모델이 Tool을 그만 요청할 때까지 모델 호출과 Tool 실행을 되풀이하는 그래프를 돌린다.

    `context`는 그래프의 실행 문맥으로 넘겨 프롬프트와 Tool이 읽는다. 글은 모델이 쓰는 대로
    내보내고, 진행 표시는 미들웨어와 Tool이 그래프 스트림에 넣은 것을 그대로 내보낸다.
    출처는 Tool이 그래프 상태에 더한 것을 마지막 상태에서 읽는다.
    """
    parts: list[str] = []
    final: Mapping[str, Any] = {}
    stream = graph.astream(
        {"messages": messages},
        config=RunnableConfig(run_name=RUN_NAME),
        context=context,
        stream_mode=["custom", "messages", "values"],
    )
    async with aclosing(stream) as graph_stream:
        async for mode, payload in graph_stream:
            if mode == "custom":
                yield cast(TutorEvent, payload)
            elif mode == "messages":
                chunk, metadata = payload
                if metadata.get("langgraph_node") == MODEL_NODE and chunk.text:
                    parts.append(chunk.text)
                    yield Delta(text=chunk.text)
            else:
                final = payload
    answer = "".join(parts)
    if not answer.strip():
        logger.warning("OpenAI가 빈 답을 돌려줬습니다.")
        raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE)
    yield Done(answer=answer, sources=_unique_sources(final.get("sources", [])))


def _unique_sources(sources: Sequence[Source]) -> list[Source]:
    """찾은 순서대로, 같은 글은 처음 찾은 것 하나만 남긴다."""
    unique: dict[int, Source] = {}
    for source in sources:
        unique.setdefault(source.post_id, source)
    return list(unique.values())
