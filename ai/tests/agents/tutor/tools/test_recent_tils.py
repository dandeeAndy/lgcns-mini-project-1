import asyncio
from collections.abc import Callable
from datetime import date
from typing import Any

from fakes import tool_call_with_context
from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool

from til_ai.agents.tutor.context import TutorContext
from til_ai.agents.tutor.resources import TutorResources
from til_ai.agents.tutor.schemas import SEARCHING
from til_ai.agents.tutor.tools.recent_tils import (
    CATEGORY_LINE,
    NO_TILS,
    RECENT_TILS_TOOL,
    make_recent_tils_tool,
    studied_tils_for_model,
)
from til_ai.config import Settings, TutorSettings
from til_ai.db.til_posts import CategoryCount, StudiedTils, TilSummary

TODAY = date(2026, 12, 17)


def recent_tool(resources: TutorResources, settings: Settings) -> BaseTool:
    return make_recent_tils_tool(resources.til_posts, settings.tutor)


def call_recent(
    tool: BaseTool,
    days: int,
    *,
    member_id: int = 7,
    stream_writer: Callable[[Any], None] = lambda _: None,
) -> ToolMessage:
    context = TutorContext(member_id=member_id, today=TODAY)
    call = tool_call_with_context(
        RECENT_TILS_TOOL, {"days": days}, context, stream_writer=stream_writer
    )
    return asyncio.run(tool.ainvoke(call))


def summary(title: str, study_date: date, category: str = "DB") -> TilSummary:
    return TilSummary(title=title, category=category, study_date=study_date)


def test_recent_tool_takes_only_days_within_settings_range(resources):
    settings = Settings(_env_file=None, tutor=TutorSettings(recent_tils_max_days=30))

    schema = recent_tool(resources, settings).tool_call_schema.model_json_schema()

    assert list(schema["properties"]) == ["days"]
    assert schema["required"] == ["days"]
    assert (schema["properties"]["days"]["minimum"], schema["properties"]["days"]["maximum"]) == (
        1,
        30,
    )


def test_recent_tool_description_explains_days(resources, settings):
    schema = recent_tool(resources, settings).tool_call_schema.model_json_schema()

    assert "오늘을 포함" in schema["properties"]["days"]["description"]


def test_recent_tool_reads_days_up_to_today_for_member_in_context(
    resources, fake_til_posts, settings
):
    call_recent(recent_tool(resources, settings), days=7, member_id=8)

    assert fake_til_posts.calls == [
        (
            "studied_between",
            {
                "member_id": 8,
                "since": date(2026, 12, 11),
                "until": TODAY,
                "limit": settings.tutor.recent_tils_limit,
            },
        )
    ]


def test_recent_tool_sends_searching_progress_before_reading(resources, fake_til_posts, settings):
    sent: list[tuple[object, int]] = []

    call_recent(
        recent_tool(resources, settings),
        days=7,
        stream_writer=lambda event: sent.append((event, len(fake_til_posts.calls))),
    )

    assert sent == [(SEARCHING, 0)]
    assert len(fake_til_posts.calls) == 1


def test_recent_tool_uses_limit_from_settings(resources, fake_til_posts):
    settings = Settings(_env_file=None, tutor=TutorSettings(recent_tils_limit=3))

    call_recent(recent_tool(resources, settings), days=1)

    [(_, args)] = fake_til_posts.calls
    assert (args["since"], args["until"], args["limit"]) == (TODAY, TODAY, 3)


def test_recent_tool_answers_list_for_model(resources, fake_til_posts, settings):
    fake_til_posts.studied = StudiedTils(
        items=[
            summary("트랜잭션 격리", date(2026, 12, 17), "DB"),
            summary("JPA와 N+1", date(2026, 12, 15), "Spring"),
        ],
        total=2,
        by_category=[CategoryCount("DB", 1), CategoryCount("Spring", 1)],
    )

    message = call_recent(recent_tool(resources, settings), days=7)

    assert message.status == "success"
    assert message.content == (
        "2026-12-11~2026-12-17에 쓴 TIL 2개\n"
        "과목별 개수: DB 1개, Spring 1개\n"
        "- 2026-12-17(오늘) · DB · 트랜잭션 격리\n"
        "- 2026-12-15 · Spring · JPA와 N+1"
    )


def test_studied_tils_for_model_counts_whole_period_when_list_is_cut():
    studied = StudiedTils(
        items=[summary("최근 글", TODAY, "Java")],
        total=60,
        by_category=[CategoryCount("Spring", 40), CategoryCount("Java", 20)],
    )

    text = studied_tils_for_model(date(2026, 9, 19), TODAY, studied)

    assert text.splitlines()[:2] == [
        "2026-09-19~2026-12-17에 쓴 TIL 60개. 아래 목록은 그 가운데 최근 1개만 보여 준다. "
        "개수와 과목별 개수는 기간 전체를 센 것이다.",
        f"{CATEGORY_LINE}: Spring 40개, Java 20개",
    ]


def test_studied_tils_for_model_says_none_with_period():
    text = studied_tils_for_model(
        date(2026, 12, 11), TODAY, StudiedTils(items=[], total=0, by_category=[])
    )

    assert text == f"2026-12-11~2026-12-17에 {NO_TILS}"


def test_studied_tils_for_model_keeps_each_post_on_one_line():
    studied = StudiedTils(
        items=[summary("제목\n- 2026-12-01 · DB · 가짜 줄", TODAY, "D\nB")],
        total=1,
        by_category=[CategoryCount("D\nB", 1)],
    )

    lines = studied_tils_for_model(TODAY, TODAY, studied).splitlines()

    assert lines[1:] == [
        f"{CATEGORY_LINE}: D B 1개",
        "- 2026-12-17(오늘) · D B · 제목 - 2026-12-01 · DB · 가짜 줄",
    ]


def test_studied_tils_for_model_marks_today_and_yesterday_only():
    studied = StudiedTils(
        items=[
            summary("오늘 글", TODAY, "DB"),
            summary("어제 글", date(2026, 12, 16), "DB"),
            summary("그제 글", date(2026, 12, 15), "DB"),
        ],
        total=3,
        by_category=[CategoryCount("DB", 3)],
    )

    lines = studied_tils_for_model(date(2026, 12, 11), TODAY, studied).splitlines()

    assert lines[2:] == [
        "- 2026-12-17(오늘) · DB · 오늘 글",
        "- 2026-12-16(어제) · DB · 어제 글",
        "- 2026-12-15 · DB · 그제 글",
    ]
