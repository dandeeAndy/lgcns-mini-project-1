"""학습 튜터가 모델에게 보내는 시스템 프롬프트와 대화 메시지."""

from collections.abc import Sequence
from datetime import date, timedelta
from pathlib import Path

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.prompts import PromptTemplate

from til_ai.agents.tutor.schemas import ChatTurn

PROMPT_PATH = Path(__file__).with_name("prompt.md")

TUTOR_PROMPT = PromptTemplate.from_template(PROMPT_PATH.read_text(encoding="utf-8"))

WEEKDAYS = "월화수목금토일"

HISTORY_TAG = "previous_questions"
"""앞 질문들을 감싸는 태그. 이번 질문과 앞 질문의 경계를 모델이 알 수 있게 한다."""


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
    """앞 대화의 사용자 질문, 이번 질문 순서로 메시지를 만든다.

    시스템 프롬프트는 그래프가 앞에 붙인다.

    앞 대화의 튜터 답은 넣지 않는다. 모델이 튜터 답의 내용을 이번에 찾은 조각보다 앞세워
    되풀이하기 때문이다. 앞 질문은 이번 질문이 가리키는 주제를 알려 주는 자료로 묶는다.
    """
    asked = [turn.content for turn in history if turn.role == "user"]
    messages: list[BaseMessage] = []
    if asked:
        messages.append(HumanMessage(history_block(asked)))
    messages.append(HumanMessage(question))
    return messages


def history_block(asked: Sequence[str]) -> str:
    return "\n".join([f"<{HISTORY_TAG}>", *(f"- {text}" for text in asked), f"</{HISTORY_TAG}>"])
