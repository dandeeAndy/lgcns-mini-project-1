import logging
from collections.abc import AsyncGenerator, Mapping, Sequence
from contextlib import aclosing
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, cast
from zoneinfo import ZoneInfo

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnableConfig

from til_ai.agentkit.middleware.model_call_budget import ModelCallBudgetMiddleware
from til_ai.agentkit.middleware.model_errors import ModelErrorMiddleware
from til_ai.agentkit.middleware.progress import ProgressMiddleware
from til_ai.agentkit.middleware.tool_call_check import ToolCallCheckMiddleware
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
from til_ai.agents.tutor.tools.registry import build_tools
from til_ai.agents.tutor.tools.spec import BuiltTool, ToolContext
from til_ai.config import Settings, TutorSettings
from til_ai.errors import UNAVAILABLE_MESSAGE, ErrorCode, ServiceError

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).with_name("prompt.md")

TUTOR_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", PROMPT_PATH.read_text(encoding="utf-8")),
        MessagesPlaceholder("history"),
        ("human", "{question}"),
    ]
)

WEEKDAYS = "월화수목금토일"

RUN_NAME = "tutor"
"""질문 하나를 처리한 실행 기록의 이름."""

MODEL_NODE = "model"
TOOLS_NODE = "tools"
"""`create_agent`가 만든 그래프에서 모델을 부르는 노드와 Tool을 실행하는 노드의 이름."""


def build_messages(question: str, history: Sequence[ChatTurn], today: date) -> list[BaseMessage]:
    """프롬프트, 앞 대화, 질문 순서로 메시지를 만든다.

    모델이 "이번 주" 같은 기간을 날 수로 바꿀 수 있게 오늘의 요일과 이번 주 월요일을 코드가
    계산해 프롬프트에 적는다.
    """
    return TUTOR_PROMPT.format_messages(
        history=[_history_message(turn) for turn in history],
        question=question,
        today=day_text(today),
        week_start=day_text(today - timedelta(days=today.weekday())),
    )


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
    model: BaseChatModel,
    resources: TutorResources,
    settings: Settings,
    now: datetime,
) -> AsyncGenerator[TutorEvent, None]:
    """질문을 바로 검사하고, 통과하면 답 이벤트 스트림을 돌려준다.

    검사에 실패하면 스트림을 돌려주기 전에 ServiceError를 낸다.
    스트림 안의 실패는 스트림을 읽을 때 ServiceError로 나온다.
    오늘은 `now`로 한 번만 정해, 프롬프트와 Tool이 같은 날을 쓴다.
    """
    limit = settings.tutor.max_question_length
    if len(request.question) > limit:
        raise ServiceError(ErrorCode.QUESTION_TOO_LONG, f"질문은 {limit}자 이하로 입력해 주세요.")
    today = tutor_today(now, settings.tutor.timezone)
    history = recent_history(request.history, settings.tutor)
    messages = build_messages(request.question, history, today)
    tools = build_tools(
        ToolContext(
            member_id=request.member_id, today=today, resources=resources, settings=settings
        )
    )
    return _answer(
        messages,
        model=model,
        tools=tools,
        max_model_calls=settings.tutor.max_model_calls,
    )


async def _answer(
    messages: list[BaseMessage],
    *,
    model: BaseChatModel,
    tools: Sequence[BuiltTool],
    max_model_calls: int,
) -> AsyncGenerator[TutorEvent, None]:
    """모델이 Tool을 그만 요청할 때까지 모델 호출과 Tool 실행을 되풀이하는 그래프를 돌린다.

    `messages`는 시스템 프롬프트로 시작한다. 글은 모델이 쓰는 대로 내보내고, 진행 표시는
    `ProgressMiddleware`가 그래프 스트림에 넣은 것을 그대로 내보낸다. 출처는 Tool 답에서 꺼낸다.
    """
    system, *conversation = messages
    graph = create_agent(
        model,
        [built.tool for built in tools],
        system_prompt=cast(SystemMessage, system),
        middleware=[
            ModelCallBudgetMiddleware(max_model_calls=max_model_calls),
            ModelErrorMiddleware(),
            ToolCallCheckMiddleware(),
            ProgressMiddleware(
                model_call_event=GENERATING,
                tool_call_events={built.spec.name: built.spec.progress for built in tools},
            ),
        ],
    )
    sources_by_tool = {built.spec.name: built.spec.sources for built in tools}
    parts: list[str] = []
    sources: list[Source] = []
    stream = graph.astream(
        {"messages": conversation},
        config=RunnableConfig(run_name=RUN_NAME),
        stream_mode=["custom", "messages", "updates"],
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
                for result in _tool_results(payload):
                    sources_of = sources_by_tool.get(result.name or "")
                    if sources_of is not None:
                        sources.extend(sources_of(result))
    answer = "".join(parts)
    if not answer.strip():
        logger.warning("OpenAI가 빈 답을 돌려줬습니다.")
        raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE)
    yield Done(answer=answer, sources=_unique_sources(sources))


def _tool_results(update: Mapping[str, Any]) -> list[ToolMessage]:
    """그래프 한 단계의 상태 변경에서 Tool 실행기가 만든 Tool 답을 꺼낸다."""
    found = update.get(TOOLS_NODE)
    if not isinstance(found, Mapping):
        return []
    return [message for message in found.get("messages", []) if isinstance(message, ToolMessage)]


def _unique_sources(sources: Sequence[Source]) -> list[Source]:
    """찾은 순서대로, 같은 글은 처음 찾은 것 하나만 남긴다."""
    unique: dict[int, Source] = {}
    for source in sources:
        unique.setdefault(source.post_id, source)
    return list(unique.values())
