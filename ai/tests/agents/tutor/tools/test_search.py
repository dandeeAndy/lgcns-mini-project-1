import asyncio
from collections.abc import Callable
from datetime import date
from typing import Any, get_type_hints

from fakes import tool_call_with_context
from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool
from langchain_core.utils.function_calling import convert_to_openai_tool
from langgraph.types import Command

from til_ai.agents.tutor.context import TutorContext
from til_ai.agents.tutor.resources import TutorResources
from til_ai.agents.tutor.schemas import SEARCHING, Source
from til_ai.agents.tutor.state import TutorState
from til_ai.agents.tutor.tools.search import (
    CHUNK_TAG,
    NO_CHUNKS_FOUND,
    SEARCH_TOOL,
    chunks_for_model,
    found_sources,
    make_search_tool,
)
from til_ai.config import Settings, TutorSettings
from til_ai.retrieval.chunking import TilPost
from til_ai.retrieval.search import FoundChunk


def til(
    post_id: int,
    member_id: int,
    title: str,
    content: str,
    study_date: date = date(2026, 12, 3),
) -> TilPost:
    return TilPost(
        post_id=post_id,
        member_id=member_id,
        title=title,
        category="DB",
        study_date=study_date,
        content=content,
    )


def search_tool(resources: TutorResources, settings: Settings) -> BaseTool:
    return make_search_tool(resources.chunk_table, settings)


def call_search(
    search: BaseTool,
    query: str = "N+1",
    *,
    member_id: int = 7,
    stream_writer: Callable[[Any], None] = lambda _: None,
    **args: object,
) -> Command[Any]:
    context = TutorContext(member_id=member_id, today=date(2026, 12, 17))
    call = tool_call_with_context(
        SEARCH_TOOL, {"query": query, **args}, context, stream_writer=stream_writer
    )
    return asyncio.run(search.ainvoke(call))


def answer_of(result: Command[Any]) -> ToolMessage:
    [answer] = result.update["messages"]
    return answer


def source(post_id: int, title: str, study_date: date = date(2026, 12, 3)) -> Source:
    return Source(post_id=post_id, title=title, study_date=study_date)


def test_search_tool_takes_query_and_optional_days_within_settings_range(resources):
    settings = Settings(_env_file=None, tutor=TutorSettings(recent_tils_max_days=30))
    search = search_tool(resources, settings)

    schema = convert_to_openai_tool(search)["function"]["parameters"]

    assert search.name == SEARCH_TOOL
    assert list(schema["properties"]) == ["query", "days"]
    assert schema["required"] == ["query"]
    [days] = [part for part in schema["properties"]["days"]["anyOf"] if part["type"] == "integer"]
    assert (days["minimum"], days["maximum"]) == (1, 30)


def test_search_tool_description_explains_its_result(resources, settings):
    function = convert_to_openai_tool(search_tool(resources, settings))["function"]

    assert f"<{CHUNK_TAG}>" in function["description"]
    assert f'"{NO_CHUNKS_FOUND}"' in function["description"]
    assert "오늘을 포함" in function["parameters"]["properties"]["days"]["description"]


def test_search_tool_sends_searching_progress_before_searching(resources, fake_store, settings):
    sent: list[tuple[object, int]] = []

    call_search(
        search_tool(resources, settings),
        stream_writer=lambda event: sent.append((event, len(fake_store.searches))),
    )

    assert sent == [(SEARCHING, 0)]
    assert len(fake_store.searches) == 1


def test_search_tool_finds_only_posts_studied_in_recent_days(resources, fake_store, settings):
    fake_store.add_post(til(1, 7, "첫날 글", "N+1", date(2026, 12, 11)))
    fake_store.add_post(til(2, 7, "하루 전 글", "N+1", date(2026, 12, 10)))
    fake_store.add_post(til(3, 7, "오늘 글", "N+1", date(2026, 12, 17)))

    result = call_search(search_tool(resources, settings), days=7)

    assert sorted(found.post_id for found in result.update["sources"]) == [1, 3]
    assert fake_store.searches[0][0] == {
        "$and": [
            {"member_id": {"$eq": 7}},
            {"study_date": {"$between": [date(2026, 12, 11), date(2026, 12, 17)]}},
        ]
    }


def test_search_tool_without_days_searches_every_date(resources, fake_store, settings):
    fake_store.add_post(til(1, 7, "옛 글", "N+1", date(2025, 1, 1)))

    result = call_search(search_tool(resources, settings))

    assert result.update["sources"] == [source(1, "옛 글", date(2025, 1, 1))]
    assert fake_store.searches[0][0] == {"member_id": {"$eq": 7}}


def test_search_tool_reads_only_member_in_context(resources, fake_store, settings):
    fake_store.add_post(til(42, 7, "JPA와 N+1", "fetch join"))
    fake_store.add_post(til(99, 8, "남의 글", "batch size"))

    result = call_search(search_tool(resources, settings), member_id=8)

    answer = answer_of(result)
    assert (answer.content, answer.name, answer.tool_call_id) == (
        "<til>\n[남의 글 / 2026-12-03]\nbatch size\n</til>",
        SEARCH_TOOL,
        "call_1",
    )
    assert result.update["sources"] == [source(99, "남의 글")]
    assert fake_store.searches[0][0] == {"member_id": {"$eq": 8}}


def test_search_tool_uses_k_and_score_threshold_from_settings(resources, fake_store):
    settings = Settings(_env_file=None, retrieval_k=2, retrieval_score_threshold=0.5)
    fake_store.add_post(til(1, 7, "가까운 글", "가깝다."))
    fake_store.add_post(til(2, 7, "먼 글", "멀다."))
    fake_store.distances = {1: 0.4, 2: 0.6}

    result = call_search(search_tool(resources, settings))

    assert result.update["sources"] == [source(1, "가까운 글")]
    assert fake_store.searches[0][1] == 2


def test_search_tool_says_nothing_found_with_no_sources(resources, settings):
    result = call_search(search_tool(resources, settings))

    assert (answer_of(result).content, answer_of(result).status) == (NO_CHUNKS_FOUND, "success")
    assert result.update["sources"] == []


def test_search_tool_writes_only_fields_of_tutor_state(resources, settings):
    result = call_search(search_tool(resources, settings))

    assert set(result.update) <= set(get_type_hints(TutorState))


def test_chunks_for_model_wraps_each_chunk_in_tag():
    found = [
        FoundChunk(
            post_id=1, title="가", study_date=date(2026, 12, 1), text="[가 / 2026-12-01]\n---"
        ),
        FoundChunk(
            post_id=2, title="나", study_date=date(2026, 12, 2), text="[나 / 2026-12-02]\n2"
        ),
    ]

    assert chunks_for_model(found) == (
        "<til>\n[가 / 2026-12-01]\n---\n</til>\n<til>\n[나 / 2026-12-02]\n2\n</til>"
    )


def test_found_sources_lists_found_posts_in_order_of_chunks():
    found = [
        FoundChunk(post_id=2, title="나", study_date=date(2026, 12, 2), text="나"),
        FoundChunk(post_id=1, title="가", study_date=date(2026, 12, 1), text="가"),
    ]

    assert found_sources(found) == [
        source(2, "나", date(2026, 12, 2)),
        source(1, "가", date(2026, 12, 1)),
    ]
