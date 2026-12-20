"""학습 튜터가 모델에게 보내는 시스템 프롬프트와 대화 메시지."""

from collections.abc import Sequence
from datetime import date, timedelta
from pathlib import Path

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.prompts import PromptTemplate

from til_ai.agents.tutor.schemas import ChatTurn

PROMPT_PATH = Path(__file__).with_name("prompt.md")

TUTOR_PROMPT = PromptTemplate.from_template(PROMPT_PATH.read_text(encoding="utf-8"))

WEEKDAYS = "월화수목금토일"


def system_prompt(today: date) -> SystemMessage:
    """오늘, 어제, 이번 주 월요일을 적은 시스템 프롬프트.

    모델이 "이번 주", "어제" 같은 기간을 Tool의 `days`와 결과에서 고를 날짜로 바꿀 수 있게,
    그 날짜를 코드가 계산해 프롬프트에 적는다.
    """
    return SystemMessage(
        TUTOR_PROMPT.format(
            today=day_text(today),
            yesterday=day_text(today - timedelta(days=1)),
            week_start=day_text(today - timedelta(days=today.weekday())),
        )
    )


def day_text(day: date) -> str:
    return f"{day.isoformat()}({WEEKDAYS[day.weekday()]}요일)"


def build_messages(question: str, history: Sequence[ChatTurn]) -> list[BaseMessage]:
    """앞 대화, 질문 순서로 메시지를 만든다. 시스템 프롬프트는 그래프가 앞에 붙인다."""
    return [*(_history_message(turn) for turn in history), HumanMessage(question)]


def _history_message(turn: ChatTurn) -> BaseMessage:
    if turn.role == "user":
        return HumanMessage(turn.content)
    return AIMessage(turn.content)
