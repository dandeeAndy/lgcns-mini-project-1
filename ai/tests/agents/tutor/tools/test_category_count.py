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
from til_ai.agents.tutor.tools.category_count import (
    CATEGORY_COUNT_TOOL,
    CONTENT_HINT,
    NO_TILS_YET,
    category_counts_for_model,
    make_category_count_tool,
)
from til_ai.agents.tutor.tools.recent_tils import RECENT_TILS_TOOL
from til_ai.agents.tutor.tools.search import SEARCH_TOOL
from til_ai.db.til_posts import CategoryCount


def count_tool(resources: TutorResources) -> BaseTool:
    return make_category_count_tool(resources.til_posts)


def call_count(
    tool: BaseTool,
    *,
    member_id: int = 7,
    stream_writer: Callable[[Any], None] = lambda _: None,
) -> ToolMessage:
    context = TutorContext(member_id=member_id, today=date(2026, 12, 17))
    call = tool_call_with_context(CATEGORY_COUNT_TOOL, {}, context, stream_writer=stream_writer)
    return asyncio.run(tool.ainvoke(call))


def test_count_tool_takes_no_arguments(resources):
    schema = count_tool(resources).tool_call_schema.model_json_schema()

    assert schema.get("properties", {}) == {}


def test_count_tool_sends_searching_progress_before_counting(resources, fake_til_posts):
    sent: list[tuple[object, int]] = []

    call_count(
        count_tool(resources),
        stream_writer=lambda event: sent.append((event, len(fake_til_posts.calls))),
    )

    assert sent == [(SEARCHING, 0)]
    assert len(fake_til_posts.calls) == 1


def test_count_tool_counts_only_member_in_context(resources, fake_til_posts):
    call_count(count_tool(resources), member_id=8)

    assert fake_til_posts.calls == [("count_by_category", {"member_id": 8})]


def test_count_tool_answers_counts_with_total(resources, fake_til_posts):
    fake_til_posts.counts = [CategoryCount("Spring", 3), CategoryCount("Java", 2)]

    message = call_count(count_tool(resources))

    assert message.status == "success"
    assert message.content == (
        f"지금까지 쓴 TIL 전체의 과목별 개수(모두 5개)\n- Spring: 3개\n- Java: 2개\n{CONTENT_HINT}"
    )


def test_category_counts_for_model_says_none_yet():
    assert category_counts_for_model([]) == NO_TILS_YET


def test_category_counts_for_model_keeps_each_category_on_one_line():
    text = category_counts_for_model([CategoryCount("Spring\n- DB: 99개", 1)])

    assert text.splitlines()[1:] == ["- Spring - DB: 99개: 1개", CONTENT_HINT]


def test_content_hint_names_tools_that_find_category_posts():
    assert RECENT_TILS_TOOL in CONTENT_HINT
    assert SEARCH_TOOL in CONTENT_HINT
