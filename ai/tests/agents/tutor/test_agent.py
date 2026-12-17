import asyncio
import logging
from datetime import date
from typing import Any

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tracers.context import collect_runs
from sqlalchemy.exc import OperationalError

from til_ai.agents.tutor import agent
from til_ai.agents.tutor.schemas import (
    ChatRequest,
    ChatTurn,
    Delta,
    Done,
    Progress,
    Source,
    TutorEvent,
)
from til_ai.agents.tutor.tools import SEARCH_TOOL
from til_ai.config import Settings, TutorSettings
from til_ai.errors import ErrorCode, ServiceError
from til_ai.retrieval.chunking import TilPost
from til_ai.retrieval.vector_store import ChunkTable

GENERATING = Progress(step="generating", message="답을 만드는 중…")
SEARCHING = Progress(step="searching", message="내 TIL에서 찾는 중…")


@pytest.fixture
def tutor_settings() -> Settings:
    return Settings(_env_file=None, tutor=TutorSettings(max_question_length=10))


@pytest.fixture
def table(fake_table, fake_store) -> ChunkTable:
    """회원 7의 글 두 개(42번은 조각이 여럿)와 회원 8의 글 하나가 든 조각 표."""
    long_body = "## 해결\nfetch join으로 풀었다.\n\n## 더\n" + "batch size도 썼다. " * 60
    fake_store.add_post(til(42, 7, "JPA와 N+1", long_body))
    fake_store.add_post(til(43, 7, "트랜잭션 격리", "REPEATABLE READ를 정리했다."))
    fake_store.add_post(til(99, 8, "남의 N+1", "남이 쓴 글이다."))
    return fake_table


def til(post_id: int, member_id: int, title: str, content: str) -> TilPost:
    return TilPost(
        post_id=post_id,
        member_id=member_id,
        title=title,
        category="DB",
        study_date=date(2026, 12, 3),
        content=content,
    )


def search(query: str, call_id: str = "call_1") -> dict[str, Any]:
    return {"name": SEARCH_TOOL, "args": {"query": query}, "id": call_id}


def source(post_id: int, title: str) -> Source:
    return Source(post_id=post_id, title=title, study_date=date(2026, 12, 3))


def ask(
    question: str,
    model: BaseChatModel,
    settings: Settings,
    history: list[ChatTurn] | None = None,
    *,
    table: ChunkTable,
    member_id: int = 7,
) -> list[TutorEvent]:
    request = ChatRequest(member_id=member_id, question=question, history=history or [])
    events = agent.run(request, model=model, table=table, settings=settings)

    async def collect() -> list[TutorEvent]:
        return [event async for event in events]

    return asyncio.run(collect())


def test_run_streams_progress_then_answer_pieces_then_done(spy_model, tutor_settings, table):
    spy_model.replies = [["N+1은 ", "연관 조회가 반복되는 ", "문제입니다."]]

    events = ask("N+1이 뭐야?", spy_model, tutor_settings, table=table)

    assert events == [
        GENERATING,
        Delta(text="N+1은 "),
        Delta(text="연관 조회가 반복되는 "),
        Delta(text="문제입니다."),
        Done(answer="N+1은 연관 조회가 반복되는 문제입니다.", sources=[]),
    ]
    assert spy_model.tool_choices == [None]


def test_run_offers_search_tool_with_only_query_to_model(spy_model, tutor_settings, table):
    ask("N+1이 뭐야?", spy_model, tutor_settings, table=table)

    [[offered]] = spy_model.tools
    assert offered["function"]["name"] == SEARCH_TOOL
    assert list(offered["function"]["parameters"]["properties"]) == ["query"]


def test_run_searches_then_answers_with_sources(spy_model, tutor_settings, table, fake_store):
    fake_store.distances = {42: 0.9}
    spy_model.replies = [[search("트랜잭션")], ["REPEATABLE READ로 ", "정리했어요."]]

    events = ask("격리 수준?", spy_model, tutor_settings, table=table)

    assert events == [
        GENERATING,
        SEARCHING,
        GENERATING,
        Delta(text="REPEATABLE READ로 "),
        Delta(text="정리했어요."),
        Done(answer="REPEATABLE READ로 정리했어요.", sources=[source(43, "트랜잭션 격리")]),
    ]
    *_, asked, found = spy_model.received[1]
    assert isinstance(asked, AIMessage)
    assert [call["args"] for call in asked.tool_calls] == [{"query": "트랜잭션"}]
    assert isinstance(found, ToolMessage)
    assert found.tool_call_id == "call_1"
    assert (
        found.content == "<til>\n[트랜잭션 격리 / 2026-12-03]\nREPEATABLE READ를 정리했다.\n</til>"
    )


def test_run_searches_only_posts_of_member_who_asked(spy_model, tutor_settings, table, fake_store):
    spy_model.replies = [[search("N+1")], ["답"], [search("N+1", "call_2")], ["답"]]

    answers = {
        member_id: ask("N+1?", spy_model, tutor_settings, table=table, member_id=member_id)[-1]
        for member_id in (7, 8)
    }

    assert answers[7].sources
    assert {found.post_id for found in answers[7].sources} <= {42, 43}
    assert answers[8].sources == [source(99, "남의 N+1")]
    assert [member for member, _ in fake_store.searches] == [
        {"member_id": {"$eq": 7}},
        {"member_id": {"$eq": 8}},
    ]


def test_run_lists_each_post_once_in_order_first_found(
    spy_model, tutor_settings, table, fake_store
):
    fake_store.found_per_search = [{43: 0.1}, {42: 0.1, 43: 0.2}]
    spy_model.replies = [[search("격리")], [search("N+1", "call_2")], ["답"]]

    [*_, done] = ask("정리한 거?", spy_model, tutor_settings, table=table)

    assert done.sources == [source(43, "트랜잭션 격리"), source(42, "JPA와 N+1")]


def test_run_answers_every_tool_call_in_one_reply(spy_model, tutor_settings, table):
    spy_model.replies = [[search("N+1", "call_1"), search("격리", "call_2")], ["답"]]

    events = ask("정리한 거?", spy_model, tutor_settings, table=table)

    assert events[:4] == [GENERATING, SEARCHING, SEARCHING, GENERATING]
    answers = [m for m in spy_model.received[1] if isinstance(m, ToolMessage)]
    assert [m.tool_call_id for m in answers] == ["call_1", "call_2"]


def test_run_keeps_text_before_tool_call_in_answer(spy_model, tutor_settings, table):
    spy_model.replies = [["찾아볼게요. ", search("N+1")], ["답입니다."]]

    events = ask("N+1?", spy_model, tutor_settings, table=table)

    assert events[:3] == [GENERATING, Delta(text="찾아볼게요. "), SEARCHING]
    assert events[-1].answer == "찾아볼게요. 답입니다."


def test_run_turns_off_tools_on_last_model_call(spy_model, table):
    settings = Settings(_env_file=None, tutor=TutorSettings(max_model_calls=3))
    spy_model.replies = [[search("a", "c1")], [search("b", "c2")], ["찾은 것으로 답"]]

    events = ask("N+1?", spy_model, settings, table=table)

    assert spy_model.tool_choices == [None, None, "none"]
    assert events.count(GENERATING) == 3
    assert events[-1].answer == "찾은 것으로 답"


def test_run_does_not_run_tools_requested_on_last_model_call(spy_model, table, fake_store, caplog):
    caplog.set_level(logging.WARNING)
    settings = Settings(_env_file=None, tutor=TutorSettings(max_model_calls=3))
    spy_model.replies = [[search("N+1")]]

    with pytest.raises(ServiceError) as caught:
        ask("N+1?", spy_model, settings, table=table)

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert len(spy_model.received) == 3
    assert len(fake_store.searches) == 2
    assert "상한" in caplog.text


@pytest.mark.parametrize(
    ("call", "expected_in_answer"),
    [
        ({"name": SEARCH_TOOL, "args": {}, "id": "call_1"}, "query"),
        ({"name": SEARCH_TOOL, "args": "검색어는 N+1", "id": "call_1"}, "JSON"),
        ({"name": "delete_everything", "args": {}, "id": "call_1"}, "delete_everything"),
    ],
    ids=["missing-argument", "unreadable-arguments", "unknown-tool"],
)
def test_run_answers_bad_tool_call_with_error_and_lets_model_retry(
    spy_model, tutor_settings, table, fake_store, call, expected_in_answer
):
    spy_model.replies = [[call], ["다시 답"]]

    events = ask("N+1?", spy_model, tutor_settings, table=table)

    assert SEARCHING not in events
    assert fake_store.searches == []

    [answer] = [m for m in spy_model.received[1] if isinstance(m, ToolMessage)]
    assert answer.tool_call_id == "call_1"
    assert expected_in_answer in answer.content
    assert events[-1] == Done(answer="다시 답", sources=[])


def test_run_raises_inside_stream_when_search_fails(spy_model, tutor_settings, table, fake_store):
    fake_store.error = OperationalError("SELECT ...", {}, Exception("connection refused"))
    spy_model.replies = [[search("N+1")], ["답"]]
    events: list[TutorEvent] = []

    async def collect() -> None:
        request = ChatRequest(member_id=7, question="N+1?")
        async for event in agent.run(
            request, model=spy_model, table=table, settings=tutor_settings
        ):
            events.append(event)

    with pytest.raises(ServiceError) as caught:
        asyncio.run(collect())

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert events == [GENERATING, SEARCHING]


def test_run_sends_tutor_prompt_and_question(spy_model, tutor_settings, table):
    ask("N+1이 뭐야?", spy_model, tutor_settings, table=table)

    assert spy_model.received == [agent.build_messages("N+1이 뭐야?", [])]


def test_run_sends_history_between_prompt_and_question(spy_model, tutor_settings, table):
    history = [
        ChatTurn(role="user", content="N+1이 뭐야?"),
        ChatTurn(role="assistant", content="연관 조회가 반복되는 문제입니다."),
    ]

    ask("해결법은?", spy_model, tutor_settings, history, table=table)

    assert spy_model.received == [agent.build_messages("해결법은?", history)]


def test_run_accepts_question_at_max_length(spy_model, tutor_settings, table):
    ask("가" * 10, spy_model, tutor_settings, table=table)

    assert len(spy_model.received) == 1


def test_run_measures_length_after_trimming(spy_model, tutor_settings, table):
    ask("  " + "가" * 10 + "  ", spy_model, tutor_settings, table=table)

    assert len(spy_model.received) == 1


def test_run_rejects_long_question_before_returning_stream(spy_model, tutor_settings, table):
    request = ChatRequest(member_id=7, question="가" * 11)

    with pytest.raises(ServiceError) as caught:
        agent.run(request, model=spy_model, table=table, settings=tutor_settings)

    assert caught.value.code is ErrorCode.QUESTION_TOO_LONG
    assert "10자" in caught.value.message
    assert spy_model.received == []


@pytest.mark.parametrize("pieces", [[""], [" ", "\n"]], ids=["empty", "blank"])
def test_run_raises_inside_stream_when_model_gives_empty_answer(
    spy_model, tutor_settings, table, pieces
):
    spy_model.replies = [pieces]

    with pytest.raises(ServiceError) as caught:
        ask("N+1이 뭐야?", spy_model, tutor_settings, table=table)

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


def test_run_sends_only_recent_history(spy_model, table):
    settings = Settings(_env_file=None, tutor=TutorSettings(max_history_chars=5))

    ask("해결법은?", spy_model, settings, turns("질문1", "답1", "질문2", "답2"), table=table)

    assert spy_model.received == [agent.build_messages("해결법은?", turns("질문2", "답2"))]


def test_run_groups_model_tool_and_retriever_calls_under_one_run(spy_model, tutor_settings, table):
    spy_model.replies = [[search("N+1")], ["답"]]

    with collect_runs() as collected:
        ask("N+1?", spy_model, tutor_settings, table=table)

    [root] = collected.traced_runs
    [tool_run] = [run for run in root.child_runs if run.run_type == "tool"]
    assert root.name == "tutor"
    assert root.outputs is not None and root.outputs["answer"] == "답"
    assert [run.run_type for run in root.child_runs] == ["llm", "tool", "llm"]
    assert [run.run_type for run in tool_run.child_runs] == ["retriever"]
