import logging
from collections.abc import AsyncGenerator, Sequence
from pathlib import Path

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from til_ai.agentkit.chat_model import stream_answer
from til_ai.agents.tutor.schemas import (
    ChatRequest,
    ChatTurn,
    Delta,
    Done,
    Progress,
    TutorEvent,
)
from til_ai.config import Settings, TutorSettings
from til_ai.errors import ErrorCode, ServiceError

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).with_name("prompt.md")

TUTOR_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", PROMPT_PATH.read_text(encoding="utf-8")),
        MessagesPlaceholder("history"),
        ("human", "{question}"),
    ]
)

GENERATING = Progress(step="generating", message="답을 만드는 중…")


def build_messages(question: str, history: Sequence[ChatTurn]) -> list[BaseMessage]:
    return TUTOR_PROMPT.format_messages(
        context="", history=[_history_message(turn) for turn in history], question=question
    )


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
    request: ChatRequest, *, model: BaseChatModel, settings: Settings
) -> AsyncGenerator[TutorEvent, None]:
    """질문을 바로 검사하고, 통과하면 답 이벤트 스트림을 돌려준다.

    검사에 실패하면 스트림을 돌려주기 전에 ServiceError를 낸다.
    스트림 안의 실패는 스트림을 읽을 때 ServiceError로 나온다.
    """
    limit = settings.tutor.max_question_length
    if len(request.question) > limit:
        raise ServiceError(ErrorCode.QUESTION_TOO_LONG, f"질문은 {limit}자 이하로 입력해 주세요.")
    messages = build_messages(request.question, recent_history(request.history, settings.tutor))
    return _answer(messages, model)


async def _answer(
    messages: list[BaseMessage], model: BaseChatModel
) -> AsyncGenerator[TutorEvent, None]:
    yield GENERATING
    parts: list[str] = []
    async for text in stream_answer(model=model, messages=messages):
        parts.append(text)
        yield Delta(text=text)
    yield Done(answer="".join(parts), sources=[])
