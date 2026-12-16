from pathlib import Path

from langchain_core.messages import BaseMessage
from langchain_core.prompts import ChatPromptTemplate

PROMPT_PATH = Path(__file__).with_name("prompt.md")

TUTOR_PROMPT = ChatPromptTemplate.from_messages(
    [("system", PROMPT_PATH.read_text(encoding="utf-8")), ("human", "{question}")]
)


def build_messages(question: str) -> list[BaseMessage]:
    return TUTOR_PROMPT.format_messages(context="", question=question)
