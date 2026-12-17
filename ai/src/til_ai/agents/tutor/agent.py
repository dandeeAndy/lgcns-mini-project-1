from collections.abc import AsyncGenerator
from pathlib import Path

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_core.prompts import ChatPromptTemplate

from til_ai.agentkit.chat_model import stream_answer
from til_ai.agents.tutor.schemas import ChatRequest, Delta, Done, Progress, TutorEvent
from til_ai.config import Settings
from til_ai.errors import ErrorCode, ServiceError

PROMPT_PATH = Path(__file__).with_name("prompt.md")

TUTOR_PROMPT = ChatPromptTemplate.from_messages(
    [("system", PROMPT_PATH.read_text(encoding="utf-8")), ("human", "{question}")]
)

GENERATING = Progress(step="generating", message="답을 만드는 중…")


def build_messages(question: str) -> list[BaseMessage]:
    return TUTOR_PROMPT.format_messages(context="", question=question)


def run(
    request: ChatRequest, *, model: BaseChatModel, settings: Settings
) -> AsyncGenerator[TutorEvent, None]:
    """질문을 바로 검사하고, 통과하면 답 이벤트 스트림을 돌려준다.

    검사에 실패하면 스트림을 돌려주기 전에 ServiceError를 낸다.
    스트림 안의 실패는 스트림을 읽을 때 ServiceError로 나온다.
    """
    if len(request.question) > settings.max_question_length:
        raise ServiceError(
            ErrorCode.QUESTION_TOO_LONG,
            f"질문은 {settings.max_question_length}자 이하로 입력해 주세요.",
        )
    return _answer(request.question, model)


async def _answer(question: str, model: BaseChatModel) -> AsyncGenerator[TutorEvent, None]:
    yield GENERATING
    parts: list[str] = []
    async for text in stream_answer(model=model, messages=build_messages(question)):
        parts.append(text)
        yield Delta(text=text)
    yield Done(answer="".join(parts), sources=[])
