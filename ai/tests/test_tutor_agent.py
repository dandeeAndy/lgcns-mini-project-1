import asyncio
from collections.abc import AsyncIterator
from typing import Any

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from pydantic import Field

from til_ai.agents.tutor import agent
from til_ai.agents.tutor.schemas import ChatRequest, Delta, Done, Progress, TutorEvent
from til_ai.config import Settings
from til_ai.errors import ErrorCode, ServiceError


class SpyChatModel(BaseChatModel):
    pieces: list[str] = ["N+1은 ", "연관 조회가 반복되는 ", "문제입니다."]
    received: list[list[BaseMessage]] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "spy"

    def _generate(self, messages: list[BaseMessage], *_: Any, **__: Any) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=AIMessage("".join(self.pieces)))])

    async def _astream(
        self, messages: list[BaseMessage], *_: Any, **__: Any
    ) -> AsyncIterator[ChatGenerationChunk]:
        self.received.append(messages)
        for piece in self.pieces:
            yield ChatGenerationChunk(message=AIMessageChunk(content=piece))


@pytest.fixture
def tutor_settings() -> Settings:
    return Settings(_env_file=None, max_question_length=10)


def ask(question: str, model: BaseChatModel, settings: Settings) -> list[TutorEvent]:
    events = agent.run(ChatRequest(member_id=7, question=question), model=model, settings=settings)

    async def collect() -> list[TutorEvent]:
        return [event async for event in events]

    return asyncio.run(collect())


def test_run_streams_progress_then_answer_pieces_then_done(tutor_settings):
    events = ask("N+1이 뭐야?", SpyChatModel(), tutor_settings)

    assert events == [
        Progress(step="generating", message="답을 만드는 중…"),
        Delta(text="N+1은 "),
        Delta(text="연관 조회가 반복되는 "),
        Delta(text="문제입니다."),
        Done(answer="N+1은 연관 조회가 반복되는 문제입니다.", sources=[]),
    ]


def test_run_sends_tutor_prompt_and_question(tutor_settings):
    model = SpyChatModel()

    ask("N+1이 뭐야?", model, tutor_settings)

    assert model.received == [agent.build_messages("N+1이 뭐야?")]


def test_run_accepts_question_at_max_length(tutor_settings):
    model = SpyChatModel()

    ask("가" * 10, model, tutor_settings)

    assert len(model.received) == 1


def test_run_measures_length_after_trimming(tutor_settings):
    model = SpyChatModel()

    ask("  " + "가" * 10 + "  ", model, tutor_settings)

    assert len(model.received) == 1


def test_run_rejects_long_question_before_returning_stream(tutor_settings):
    model = SpyChatModel()
    request = ChatRequest(member_id=7, question="가" * 11)

    with pytest.raises(ServiceError) as caught:
        agent.run(request, model=model, settings=tutor_settings)

    assert caught.value.code is ErrorCode.QUESTION_TOO_LONG
    assert "10자" in caught.value.message
    assert model.received == []


def test_run_raises_inside_stream_when_model_gives_empty_answer(tutor_settings):
    with pytest.raises(ServiceError) as caught:
        ask("N+1이 뭐야?", SpyChatModel(pieces=[" ", "\n"]), tutor_settings)

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE


def test_default_max_question_length_matches_contract():
    assert Settings.model_fields["max_question_length"].default == 500
