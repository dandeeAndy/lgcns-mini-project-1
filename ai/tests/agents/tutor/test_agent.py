import asyncio
import logging

import pytest
from langchain_core.language_models import BaseChatModel

from til_ai.agents.tutor import agent
from til_ai.agents.tutor.schemas import ChatRequest, ChatTurn, Delta, Done, Progress, TutorEvent
from til_ai.config import Settings, TutorSettings
from til_ai.errors import ErrorCode, ServiceError


@pytest.fixture
def tutor_settings() -> Settings:
    return Settings(_env_file=None, tutor=TutorSettings(max_question_length=10))


def ask(
    question: str,
    model: BaseChatModel,
    settings: Settings,
    history: list[ChatTurn] | None = None,
) -> list[TutorEvent]:
    request = ChatRequest(member_id=7, question=question, history=history or [])
    events = agent.run(request, model=model, settings=settings)

    async def collect() -> list[TutorEvent]:
        return [event async for event in events]

    return asyncio.run(collect())


def test_run_streams_progress_then_answer_pieces_then_done(spy_model, tutor_settings):
    spy_model.pieces = ["N+1은 ", "연관 조회가 반복되는 ", "문제입니다."]

    events = ask("N+1이 뭐야?", spy_model, tutor_settings)

    assert events == [
        Progress(step="generating", message="답을 만드는 중…"),
        Delta(text="N+1은 "),
        Delta(text="연관 조회가 반복되는 "),
        Delta(text="문제입니다."),
        Done(answer="N+1은 연관 조회가 반복되는 문제입니다.", sources=[]),
    ]


def test_run_sends_tutor_prompt_and_question(spy_model, tutor_settings):
    ask("N+1이 뭐야?", spy_model, tutor_settings)

    assert spy_model.received == [agent.build_messages("N+1이 뭐야?", [])]


def test_run_sends_history_between_prompt_and_question(spy_model, tutor_settings):
    history = [
        ChatTurn(role="user", content="N+1이 뭐야?"),
        ChatTurn(role="assistant", content="연관 조회가 반복되는 문제입니다."),
    ]

    ask("해결법은?", spy_model, tutor_settings, history)

    assert spy_model.received == [agent.build_messages("해결법은?", history)]


def test_run_accepts_question_at_max_length(spy_model, tutor_settings):
    ask("가" * 10, spy_model, tutor_settings)

    assert len(spy_model.received) == 1


def test_run_measures_length_after_trimming(spy_model, tutor_settings):
    ask("  " + "가" * 10 + "  ", spy_model, tutor_settings)

    assert len(spy_model.received) == 1


def test_run_rejects_long_question_before_returning_stream(spy_model, tutor_settings):
    request = ChatRequest(member_id=7, question="가" * 11)

    with pytest.raises(ServiceError) as caught:
        agent.run(request, model=spy_model, settings=tutor_settings)

    assert caught.value.code is ErrorCode.QUESTION_TOO_LONG
    assert "10자" in caught.value.message
    assert spy_model.received == []


def test_run_raises_inside_stream_when_model_gives_empty_answer(spy_model, tutor_settings):
    spy_model.pieces = [" ", "\n"]

    with pytest.raises(ServiceError) as caught:
        ask("N+1이 뭐야?", spy_model, tutor_settings)

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE


def test_default_max_question_length_matches_contract():
    assert Settings(_env_file=None).tutor.max_question_length == 500


def turns(*contents: str) -> list[ChatTurn]:
    """질문과 답이 번갈아 오는 앞 대화를 만든다."""
    roles = ("user", "assistant")
    return [ChatTurn(role=roles[i % 2], content=text) for i, text in enumerate(contents)]


def test_recent_history_keeps_whole_conversation_within_budget():
    history = turns(*[f"질문{n}" if n % 2 == 0 else f"답{n}" for n in range(100)])

    assert agent.recent_history(history, TutorSettings()) == history


def test_recent_history_does_not_start_with_tutor_answer():
    history = turns("질문1", "답1", "질문2", "답2", "질문3", "답3")

    kept = agent.recent_history(history, TutorSettings(max_history_chars=8))

    assert kept == turns("질문3", "답3")


def test_recent_history_drops_oldest_turns_over_char_limit():
    history = turns("가" * 30, "나" * 30, "다" * 10, "라" * 10)

    kept = agent.recent_history(history, TutorSettings(max_history_chars=25))

    assert kept == turns("다" * 10, "라" * 10)


def test_recent_history_can_be_turned_off():
    assert agent.recent_history(turns("질문1", "답1"), TutorSettings(max_history_chars=0)) == []


def test_recent_history_logs_counts_but_not_contents(caplog):
    caplog.set_level(logging.WARNING)

    agent.recent_history(
        turns("비밀 질문", "비밀 답", "질문2", "답2"), TutorSettings(max_history_chars=5)
    )

    assert "4줄 가운데" in caplog.text
    assert "비밀" not in caplog.text


def test_run_sends_only_recent_history(spy_model):
    settings = Settings(_env_file=None, tutor=TutorSettings(max_history_chars=5))

    ask("해결법은?", spy_model, settings, turns("질문1", "답1", "질문2", "답2"))

    assert spy_model.received == [agent.build_messages("해결법은?", turns("질문2", "답2"))]
