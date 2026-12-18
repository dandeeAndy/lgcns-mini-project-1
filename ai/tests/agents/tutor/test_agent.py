import asyncio
import logging
from collections.abc import AsyncGenerator, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, date, datetime, timedelta, timezone
from typing import Any

import pytest
from fakes import NOW
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from langchain_core.tracers.context import register_configure_hook
from langchain_core.tracers.run_collector import RunCollectorCallbackHandler
from langchain_core.tracers.schemas import Run
from sqlalchemy.exc import OperationalError

from til_ai.agents.tutor import agent
from til_ai.agents.tutor.resources import TutorResources
from til_ai.agents.tutor.schemas import (
    ChatRequest,
    ChatTurn,
    Delta,
    Done,
    Progress,
    Source,
    TutorEvent,
)
from til_ai.agents.tutor.tools.category_count import CATEGORY_COUNT_TOOL
from til_ai.agents.tutor.tools.recent_tils import RECENT_TILS_TOOL, studied_tils_for_model
from til_ai.agents.tutor.tools.search import SEARCH_TOOL
from til_ai.config import Settings, TutorSettings
from til_ai.db.til_posts import CategoryCount, StudiedTils, TilSummary
from til_ai.errors import UNAVAILABLE_MESSAGE, ErrorCode, ServiceError
from til_ai.retrieval.chunking import TilPost

GENERATING = Progress(step="generating", message="답을 만드는 중…")
SEARCHING = Progress(step="searching", message="내 TIL에서 찾는 중…")
TODAY = date(2026, 12, 17)


@pytest.fixture
def tutor_settings() -> Settings:
    return Settings(
        _env_file=None, tutor=TutorSettings(max_question_length=10, recent_tils_max_days=30)
    )


@pytest.fixture
def tutor_resources(resources, fake_store) -> TutorResources:
    """회원 7의 글 두 개(42번은 조각이 여럿)와 회원 8의 글 하나가 조각 표에 든 자원."""
    long_body = "## 해결\nfetch join으로 풀었다.\n\n## 더\n" + "batch size도 썼다. " * 60
    fake_store.add_post(til(42, 7, "JPA와 N+1", long_body))
    fake_store.add_post(til(43, 7, "트랜잭션 격리", "REPEATABLE READ를 정리했다."))
    fake_store.add_post(til(99, 8, "남의 N+1", "남이 쓴 글이다."))
    return resources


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


def start(
    request: ChatRequest,
    model: BaseChatModel,
    settings: Settings,
    tutor_resources: TutorResources,
    *,
    now: datetime = NOW,
) -> AsyncGenerator[TutorEvent, None]:
    """서버가 기동할 때처럼 그래프를 만들고, 그 그래프로 질문 하나의 이벤트 스트림을 연다."""
    graph = agent.build_graph(model, tutor_resources, settings)
    return agent.run(request, graph=graph, settings=settings, now=now)


def sent_messages(question: str, history: list[ChatTurn]) -> list[BaseMessage]:
    """`TODAY`에 받은 질문으로 모델이 받는 메시지: 시스템 프롬프트, 앞 대화, 질문."""
    return [agent.system_prompt(TODAY), *agent.build_messages(question, history)]


def ask(
    question: str,
    model: BaseChatModel,
    settings: Settings,
    history: list[ChatTurn] | None = None,
    *,
    tutor_resources: TutorResources,
    member_id: int = 7,
    now: datetime = NOW,
) -> list[TutorEvent]:
    request = ChatRequest(member_id=member_id, question=question, history=history or [])
    events = start(request, model, settings, tutor_resources, now=now)

    async def collect() -> list[TutorEvent]:
        return [event async for event in events]

    return asyncio.run(collect())


def test_run_streams_progress_then_answer_pieces_then_done(
    spy_model, tutor_settings, tutor_resources
):
    spy_model.replies = [["N+1은 ", "연관 조회가 반복되는 ", "문제입니다."]]

    events = ask("N+1이 뭐야?", spy_model, tutor_settings, tutor_resources=tutor_resources)

    assert events == [
        GENERATING,
        Delta(text="N+1은 "),
        Delta(text="연관 조회가 반복되는 "),
        Delta(text="문제입니다."),
        Done(answer="N+1은 연관 조회가 반복되는 문제입니다.", sources=[]),
    ]
    assert spy_model.tool_choices == [None]


def test_run_offers_three_tools_to_model(spy_model, tutor_settings, tutor_resources):
    ask("N+1이 뭐야?", spy_model, tutor_settings, tutor_resources=tutor_resources)

    [offered] = spy_model.tools
    assert [tool["function"]["name"] for tool in offered] == [
        SEARCH_TOOL,
        RECENT_TILS_TOOL,
        CATEGORY_COUNT_TOOL,
    ]


def test_run_searches_then_answers_with_sources(
    spy_model, tutor_settings, tutor_resources, fake_store
):
    fake_store.distances = {42: 0.9}
    spy_model.replies = [[search("트랜잭션")], ["REPEATABLE READ로 ", "정리했어요."]]

    events = ask("격리 수준?", spy_model, tutor_settings, tutor_resources=tutor_resources)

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


def test_run_searches_only_posts_of_member_who_asked(
    spy_model, tutor_settings, tutor_resources, fake_store
):
    spy_model.replies = [[search("N+1")], ["답"], [search("N+1", "call_2")], ["답"]]

    answers = {
        member_id: ask(
            "N+1?", spy_model, tutor_settings, tutor_resources=tutor_resources, member_id=member_id
        )[-1]
        for member_id in (7, 8)
    }

    assert answers[7].sources
    assert {found.post_id for found in answers[7].sources} <= {42, 43}
    assert answers[8].sources == [source(99, "남의 N+1")]
    assert [member for member, _ in fake_store.searches] == [
        {"member_id": {"$eq": 7}},
        {"member_id": {"$eq": 8}},
    ]


def test_one_graph_answers_each_member_from_own_posts(
    spy_model, tutor_settings, tutor_resources, fake_store
):
    graph = agent.build_graph(spy_model, tutor_resources, tutor_settings)
    spy_model.replies = [[search("N+1")], ["답"], [search("N+1", "call_2")], ["답"]]

    async def answer(member_id: int) -> Done:
        request = ChatRequest(member_id=member_id, question="N+1?")
        events = agent.run(request, graph=graph, settings=tutor_settings, now=NOW)
        return [event async for event in events][-1]

    first, second = asyncio.run(answer(7)), asyncio.run(answer(8))

    assert {found.post_id for found in first.sources} <= {42, 43}
    assert second.sources == [source(99, "남의 N+1")]
    assert [member for member, _ in fake_store.searches] == [
        {"member_id": {"$eq": 7}},
        {"member_id": {"$eq": 8}},
    ]


def test_run_ignores_member_the_model_puts_in_tool_arguments(
    spy_model, tutor_settings, tutor_resources, fake_store
):
    forged = {"query": "N+1", "runtime": {"context": {"member_id": 8}}, "member_id": 8}
    spy_model.replies = [[{"name": SEARCH_TOOL, "args": forged, "id": "call_1"}], ["답"]]

    events = ask("N+1?", spy_model, tutor_settings, tutor_resources=tutor_resources, member_id=7)

    assert [member for member, _ in fake_store.searches] == [{"member_id": {"$eq": 7}}]
    assert {found.post_id for found in events[-1].sources} <= {42, 43}


def test_run_lists_each_post_once_in_order_first_found(
    spy_model, tutor_settings, tutor_resources, fake_store
):
    fake_store.found_per_search = [{43: 0.1}, {42: 0.1, 43: 0.2}]
    spy_model.replies = [[search("격리")], [search("N+1", "call_2")], ["답"]]

    [*_, done] = ask("정리한 거?", spy_model, tutor_settings, tutor_resources=tutor_resources)

    assert done.sources == [source(43, "트랜잭션 격리"), source(42, "JPA와 N+1")]


def test_run_answers_every_tool_call_in_one_reply(spy_model, tutor_settings, tutor_resources):
    spy_model.replies = [[search("N+1", "call_1"), search("격리", "call_2")], ["답"]]

    events = ask("정리한 거?", spy_model, tutor_settings, tutor_resources=tutor_resources)

    assert events[:4] == [GENERATING, SEARCHING, SEARCHING, GENERATING]
    answers = [m for m in spy_model.received[1] if isinstance(m, ToolMessage)]
    assert [m.tool_call_id for m in answers] == ["call_1", "call_2"]


def test_run_keeps_text_before_tool_call_in_answer(spy_model, tutor_settings, tutor_resources):
    spy_model.replies = [["찾아볼게요. ", search("N+1")], ["답입니다."]]

    events = ask("N+1?", spy_model, tutor_settings, tutor_resources=tutor_resources)

    assert events[:3] == [GENERATING, Delta(text="찾아볼게요. "), SEARCHING]
    assert events[-1].answer == "찾아볼게요. 답입니다."


def test_run_turns_off_tools_on_last_model_call(spy_model, tutor_resources):
    settings = Settings(_env_file=None, tutor=TutorSettings(max_model_calls=3))
    spy_model.replies = [[search("a", "c1")], [search("b", "c2")], ["찾은 것으로 답"]]

    events = ask("N+1?", spy_model, settings, tutor_resources=tutor_resources)

    assert spy_model.tool_choices == [None, None, "none"]
    assert events.count(GENERATING) == 3
    assert events[-1].answer == "찾은 것으로 답"


def test_run_keeps_sources_found_before_reaching_model_call_limit(
    spy_model, tutor_resources, fake_store
):
    settings = Settings(_env_file=None, tutor=TutorSettings(max_model_calls=3))
    fake_store.found_per_search = [{43: 0.1}, {42: 0.1}]
    spy_model.replies = [
        [search("격리", "c1")],
        [search("N+1", "c2")],
        ["찾은 것으로 답", search("더", "c3")],
    ]

    events = ask("정리한 거?", spy_model, settings, tutor_resources=tutor_resources)

    assert len(fake_store.searches) == 2
    assert events[-1] == Done(
        answer="찾은 것으로 답",
        sources=[source(43, "트랜잭션 격리"), source(42, "JPA와 N+1")],
    )


def test_run_does_not_run_tools_requested_on_last_model_call(
    spy_model, tutor_resources, fake_store, caplog
):
    caplog.set_level(logging.WARNING)
    settings = Settings(_env_file=None, tutor=TutorSettings(max_model_calls=3))
    spy_model.replies = [[search("N+1")]]

    with pytest.raises(ServiceError) as caught:
        ask("N+1?", spy_model, settings, tutor_resources=tutor_resources)

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert len(spy_model.received) == 3
    assert len(fake_store.searches) == 2
    assert "상한" in caplog.text


@pytest.mark.parametrize(
    ("call", "expected_in_answer"),
    [
        ({"name": SEARCH_TOOL, "args": {}, "id": "call_1"}, "query"),
        ({"name": SEARCH_TOOL, "args": "검색어는 N+1", "id": "call_1"}, "JSON"),
        ({"name": SEARCH_TOOL, "args": {"query": "  "}, "id": "call_1"}, "query"),
        ({"name": "delete_everything", "args": {}, "id": "call_1"}, "delete_everything"),
    ],
    ids=["missing-argument", "unreadable-arguments", "blank-query", "unknown-tool"],
)
def test_run_answers_bad_tool_call_with_error_and_lets_model_retry(
    spy_model, tutor_settings, tutor_resources, fake_store, call, expected_in_answer
):
    spy_model.replies = [[call], ["다시 답"]]

    events = ask("N+1?", spy_model, tutor_settings, tutor_resources=tutor_resources)

    assert SEARCHING not in events
    assert fake_store.searches == []

    [answer] = [m for m in spy_model.received[1] if isinstance(m, ToolMessage)]
    assert answer.tool_call_id == "call_1"
    assert expected_in_answer in answer.content
    assert events[-1] == Done(answer="다시 답", sources=[])


def test_run_raises_inside_stream_when_search_fails(
    spy_model, tutor_settings, tutor_resources, fake_store
):
    fake_store.error = OperationalError("SELECT ...", {}, Exception("connection refused"))
    spy_model.replies = [[search("N+1")], ["답"]]
    events: list[TutorEvent] = []

    async def collect() -> None:
        request = ChatRequest(member_id=7, question="N+1?")
        async for event in start(request, spy_model, tutor_settings, tutor_resources):
            events.append(event)

    with pytest.raises(ServiceError) as caught:
        asyncio.run(collect())

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert events == [GENERATING, SEARCHING]


def test_run_sends_tutor_prompt_and_question(spy_model, tutor_settings, tutor_resources):
    ask("N+1이 뭐야?", spy_model, tutor_settings, tutor_resources=tutor_resources)

    assert spy_model.received == [sent_messages("N+1이 뭐야?", [])]


def test_run_sends_history_between_prompt_and_question(spy_model, tutor_settings, tutor_resources):
    history = [
        ChatTurn(role="user", content="N+1이 뭐야?"),
        ChatTurn(role="assistant", content="연관 조회가 반복되는 문제입니다."),
    ]

    ask("해결법은?", spy_model, tutor_settings, history, tutor_resources=tutor_resources)

    assert spy_model.received == [sent_messages("해결법은?", history)]


def test_run_accepts_question_at_max_length(spy_model, tutor_settings, tutor_resources):
    ask("가" * 10, spy_model, tutor_settings, tutor_resources=tutor_resources)

    assert len(spy_model.received) == 1


def test_run_measures_length_after_trimming(spy_model, tutor_settings, tutor_resources):
    ask("  " + "가" * 10 + "  ", spy_model, tutor_settings, tutor_resources=tutor_resources)

    assert len(spy_model.received) == 1


def test_run_rejects_long_question_before_returning_stream(
    spy_model, tutor_settings, tutor_resources
):
    request = ChatRequest(member_id=7, question="가" * 11)

    with pytest.raises(ServiceError) as caught:
        start(request, spy_model, tutor_settings, tutor_resources)

    assert caught.value.code is ErrorCode.QUESTION_TOO_LONG
    assert "10자" in caught.value.message
    assert spy_model.received == []


@pytest.mark.parametrize("pieces", [[""], [" ", "\n"]], ids=["empty", "blank"])
def test_run_raises_inside_stream_when_model_gives_empty_answer(
    spy_model, tutor_settings, tutor_resources, pieces
):
    spy_model.replies = [pieces]

    with pytest.raises(ServiceError) as caught:
        ask("N+1이 뭐야?", spy_model, tutor_settings, tutor_resources=tutor_resources)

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


def test_run_sends_only_recent_history(spy_model, tutor_resources):
    settings = Settings(_env_file=None, tutor=TutorSettings(max_history_chars=5))

    ask(
        "해결법은?",
        spy_model,
        settings,
        turns("질문1", "답1", "질문2", "답2"),
        tutor_resources=tutor_resources,
    )

    assert spy_model.received == [sent_messages("해결법은?", turns("질문2", "답2"))]


_run_collector: ContextVar[RunCollectorCallbackHandler | None] = ContextVar(
    "tutor_test_run_collector", default=None
)
register_configure_hook(_run_collector, inheritable=True)


@contextmanager
def collect_run_tree() -> Iterator[RunCollectorCallbackHandler]:
    """LangSmith 추적기처럼 하위 실행까지 물려받는 수집기로 실행 기록을 모은다.

    `collect_runs`의 수집기는 물려받지 않아, 그래프 노드 아래의 실행이 따로 떨어진 기록으로 보인다.
    """
    collector = RunCollectorCallbackHandler()
    token = _run_collector.set(collector)
    try:
        yield collector
    finally:
        _run_collector.reset(token)


def descendants(run: Run) -> Iterator[Run]:
    for child in run.child_runs:
        yield child
        yield from descendants(child)


def test_run_groups_model_tool_and_retriever_calls_under_one_run(
    spy_model, tutor_settings, tutor_resources
):
    spy_model.replies = [[search("N+1")], ["답"]]

    with collect_run_tree() as collected:
        ask("N+1?", spy_model, tutor_settings, tutor_resources=tutor_resources)

    [root] = collected.traced_runs
    assert root.name == "tutor"
    assert root.outputs is not None and root.outputs["messages"][-1].content == "답"
    calls = [run.run_type for run in descendants(root) if run.run_type != "chain"]
    assert calls == ["llm", "tool", "retriever", "llm"]


def recent(days: Any, call_id: str = "call_1") -> dict[str, Any]:
    return {"name": RECENT_TILS_TOOL, "args": {"days": days}, "id": call_id}


def test_run_reads_recent_tils_with_searching_progress_and_no_sources(
    spy_model, tutor_settings, tutor_resources, fake_til_posts
):
    fake_til_posts.studied = StudiedTils(
        items=[TilSummary(title="트랜잭션 격리", category="DB", study_date=TODAY)],
        total=1,
        by_category=[CategoryCount("DB", 1)],
    )
    spy_model.replies = [[recent(7)], ["이번 주에 1개를 썼어요."]]

    events = ask(
        "최근 7일 글?", spy_model, tutor_settings, tutor_resources=tutor_resources, member_id=8
    )

    assert events == [
        GENERATING,
        SEARCHING,
        GENERATING,
        Delta(text="이번 주에 1개를 썼어요."),
        Done(answer="이번 주에 1개를 썼어요.", sources=[]),
    ]
    [(_, args)] = fake_til_posts.calls
    assert (args["member_id"], args["since"], args["until"]) == (8, date(2026, 12, 11), TODAY)
    [answer] = [m for m in spy_model.received[1] if isinstance(m, ToolMessage)]
    assert answer.content == studied_tils_for_model(
        date(2026, 12, 11), TODAY, fake_til_posts.studied
    )


def test_run_takes_sources_only_from_search_when_tools_are_mixed(
    spy_model, tutor_settings, tutor_resources, fake_til_posts, fake_store
):
    fake_til_posts.studied = StudiedTils(
        items=[TilSummary(title="이번 주 글", category="DB", study_date=TODAY)],
        total=1,
        by_category=[CategoryCount("DB", 1)],
    )
    fake_til_posts.counts = [CategoryCount("DB", 2)]
    fake_store.found_per_search = [{43: 0.1}]
    count = {"name": CATEGORY_COUNT_TOOL, "args": {}, "id": "call_2"}
    spy_model.replies = [[recent(7), search("격리", "call_3"), count], ["답"]]

    events = ask("7일 격리 정리?", spy_model, tutor_settings, tutor_resources=tutor_resources)

    assert events[:5] == [GENERATING, SEARCHING, SEARCHING, SEARCHING, GENERATING]
    assert [name for name, _ in fake_til_posts.calls] == ["studied_between", "count_by_category"]
    assert events[-1].sources == [source(43, "트랜잭션 격리")]


@pytest.mark.parametrize("days", [0, 31, 7.5], ids=["zero", "over-max", "fraction"])
@pytest.mark.parametrize("tool", [RECENT_TILS_TOOL, SEARCH_TOOL])
def test_run_returns_out_of_range_days_to_model_without_reading(
    spy_model, tutor_settings, tutor_resources, fake_til_posts, fake_store, tool, days
):
    args: dict[str, Any] = (
        {"days": days} if tool == RECENT_TILS_TOOL else {"query": "N+1", "days": days}
    )
    spy_model.replies = [[{"name": tool, "args": args, "id": "call_1"}], ["다시 답"]]

    events = ask("최근 글?", spy_model, tutor_settings, tutor_resources=tutor_resources)

    assert SEARCHING not in events
    assert fake_til_posts.calls == []
    assert fake_store.searches == []
    [answer] = [m for m in spy_model.received[1] if isinstance(m, ToolMessage)]
    assert answer.status == "error"
    assert "days" in answer.content


def test_run_raises_inside_stream_when_record_lookup_fails(
    spy_model, tutor_settings, tutor_resources, fake_til_posts
):
    fake_til_posts.error = ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE)
    spy_model.replies = [[recent(7)], ["답"]]
    events: list[TutorEvent] = []

    async def collect() -> None:
        request = ChatRequest(member_id=7, question="최근 글?")
        async for event in start(request, spy_model, tutor_settings, tutor_resources):
            events.append(event)

    with pytest.raises(ServiceError) as caught:
        asyncio.run(collect())

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert events == [GENERATING, SEARCHING]
    assert len(spy_model.received) == 1


def test_run_uses_same_tutor_day_in_prompt_and_tools(
    spy_model, tutor_settings, tutor_resources, fake_til_posts
):
    late_night_utc = datetime(2026, 12, 17, 15, 30, tzinfo=UTC)
    spy_model.replies = [[recent(1)], ["답"]]

    ask(
        "오늘 쓴 글?",
        spy_model,
        tutor_settings,
        tutor_resources=tutor_resources,
        now=late_night_utc,
    )

    system = spy_model.received[0][0]
    assert (
        "오늘은 2026-12-18(금요일)이고, 이번 주 월요일은 2026-12-14(월요일)이다." in system.content
    )
    [(_, args)] = fake_til_posts.calls
    assert (args["since"], args["until"]) == (date(2026, 12, 18), date(2026, 12, 18))


def test_run_follows_tutor_timezone_setting(spy_model, tutor_resources):
    settings = Settings(_env_file=None, tutor=TutorSettings(timezone="UTC"))

    ask(
        "안녕",
        spy_model,
        settings,
        tutor_resources=tutor_resources,
        now=datetime(2026, 12, 17, 15, 30, tzinfo=UTC),
    )

    assert "오늘은 2026-12-17(목요일)이고," in spy_model.received[0][0].content


def test_run_rejects_time_without_timezone_before_returning_stream(
    spy_model, tutor_settings, tutor_resources
):
    request = ChatRequest(member_id=7, question="안녕")

    with pytest.raises(ValueError, match="시간대"):
        start(
            request, spy_model, tutor_settings, tutor_resources, now=datetime(2026, 12, 17, 12, 0)
        )

    assert spy_model.received == []


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (datetime(2026, 12, 20, 14, 59, tzinfo=UTC), date(2026, 12, 20)),
        (datetime(2026, 12, 20, 15, 0, tzinfo=UTC), date(2026, 12, 21)),
        (datetime(2026, 12, 21, 0, 30, tzinfo=timezone(timedelta(hours=9))), date(2026, 12, 21)),
    ],
    ids=["before-seoul-midnight", "at-seoul-midnight", "already-seoul-time"],
)
def test_tutor_today_turns_time_into_seoul_date(now, expected):
    assert agent.tutor_today(now, "Asia/Seoul") == expected


@pytest.mark.parametrize(
    ("day", "text"),
    [(date(2026, 12, 21), "2026-12-21(월요일)"), (date(2026, 12, 27), "2026-12-27(일요일)")],
)
def test_day_text_adds_korean_weekday(day, text):
    assert agent.day_text(day) == text


@pytest.mark.parametrize(
    ("today", "monday"),
    [
        (date(2026, 12, 14), "2026-12-14(월요일)"),
        (date(2026, 12, 17), "2026-12-14(월요일)"),
        (date(2026, 12, 20), "2026-12-14(월요일)"),
        (date(2027, 1, 1), "2026-12-28(월요일)"),
    ],
    ids=["monday", "thursday", "sunday", "new-year"],
)
def test_system_prompt_tells_monday_of_this_week(today, monday):
    assert f"이번 주 월요일은 {monday}이다." in agent.system_prompt(today).content


def test_run_lists_only_posts_studied_in_period_as_sources(
    spy_model, tutor_settings, resources, fake_store
):
    fake_store.add_post(til(42, 7, "예전 N+1", "fetch join을 썼다."))
    fake_store.add_post(
        TilPost(
            post_id=50,
            member_id=7,
            title="이번 주 N+1",
            category="DB",
            study_date=date(2026, 12, 15),
            content="batch size를 썼다.",
        )
    )
    call = {"name": SEARCH_TOOL, "args": {"query": "N+1", "days": 7}, "id": "call_1"}
    spy_model.replies = [[call], ["답"]]

    [*_, done] = ask("7일 N+1?", spy_model, tutor_settings, tutor_resources=resources)

    assert done.sources == [Source(post_id=50, title="이번 주 N+1", study_date=date(2026, 12, 15))]
