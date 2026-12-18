import asyncio
from datetime import date

from langchain_core.messages import ToolMessage
from langchain_core.messages.tool import tool_call
from langchain_core.tools import BaseTool

from til_ai.agents.tutor.resources import TutorResources
from til_ai.agents.tutor.tools.category_count import (
    CATEGORY_COUNT_TOOL,
    NO_TILS_YET,
    category_counts_for_model,
    make_category_count_tool,
)
from til_ai.agents.tutor.tools.spec import ToolContext
from til_ai.config import Settings
from til_ai.db.til_posts import CategoryCount


def count_tool(resources: TutorResources, settings: Settings, *, member_id: int = 7) -> BaseTool:
    return make_category_count_tool(
        ToolContext(
            member_id=member_id, today=date(2026, 12, 17), resources=resources, settings=settings
        )
    )


def call_count(tool: BaseTool) -> ToolMessage:
    return asyncio.run(tool.ainvoke(tool_call(name=CATEGORY_COUNT_TOOL, args={}, id="call_1")))


def test_count_tool_takes_no_arguments(resources, settings):
    schema = count_tool(resources, settings).tool_call_schema.model_json_schema()

    assert schema.get("properties", {}) == {}


def test_count_tool_counts_only_bound_member(resources, fake_til_posts, settings):
    call_count(count_tool(resources, settings, member_id=8))

    assert fake_til_posts.calls == [("count_by_category", {"member_id": 8})]


def test_count_tool_answers_counts_with_total(resources, fake_til_posts, settings):
    fake_til_posts.counts = [CategoryCount("Spring", 3), CategoryCount("Java", 2)]

    message = call_count(count_tool(resources, settings))

    assert message.status == "success"
    assert message.content == (
        "지금까지 쓴 TIL 전체의 과목별 개수(모두 5개)\n- Spring: 3개\n- Java: 2개"
    )


def test_category_counts_for_model_says_none_yet():
    assert category_counts_for_model([]) == NO_TILS_YET


def test_category_counts_for_model_keeps_each_category_on_one_line():
    text = category_counts_for_model([CategoryCount("Spring\n- DB: 99개", 1)])

    assert text.splitlines()[1:] == ["- Spring - DB: 99개: 1개"]
