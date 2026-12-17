import asyncio
from datetime import date

from langchain_core.messages import ToolMessage
from langchain_core.messages.tool import tool_call

from til_ai.agents.tutor.tools import (
    NO_CHUNKS_FOUND,
    SEARCH_TOOL,
    build_tools,
    chunks_for_model,
    found_chunks,
)
from til_ai.config import Settings
from til_ai.retrieval.chunking import TilPost
from til_ai.retrieval.search import FoundChunk


def til(post_id: int, member_id: int, title: str, content: str) -> TilPost:
    return TilPost(
        post_id=post_id,
        member_id=member_id,
        title=title,
        category="DB",
        study_date=date(2026, 12, 3),
        content=content,
    )


def call_search(tools, query: str = "N+1") -> ToolMessage:
    [search] = tools
    return asyncio.run(
        search.ainvoke(tool_call(name=SEARCH_TOOL, args={"query": query}, id="call_1"))
    )


def test_search_tool_takes_only_query(fake_table, settings):
    [search] = build_tools(fake_table, member_id=7, settings=settings)

    schema = search.tool_call_schema.model_json_schema()

    assert search.name == SEARCH_TOOL
    assert list(schema["properties"]) == ["query"]
    assert schema["required"] == ["query"]


def test_search_tool_reads_only_bound_member(fake_table, fake_store, settings):
    fake_store.add_post(til(42, 7, "JPA와 N+1", "fetch join"))
    fake_store.add_post(til(99, 8, "남의 글", "batch size"))

    message = call_search(build_tools(fake_table, member_id=8, settings=settings))

    assert message.content == "<til>\n[남의 글 / 2026-12-03]\nbatch size\n</til>"
    assert message.artifact == [
        FoundChunk(
            post_id=99,
            title="남의 글",
            study_date=date(2026, 12, 3),
            text="[남의 글 / 2026-12-03]\nbatch size",
        )
    ]
    assert fake_store.searches[0][0] == {"member_id": {"$eq": 8}}


def test_search_tool_uses_k_and_score_threshold_from_settings(fake_table, fake_store):
    settings = Settings(_env_file=None, retrieval_k=2, retrieval_score_threshold=0.5)
    fake_store.add_post(til(1, 7, "가까운 글", "가깝다."))
    fake_store.add_post(til(2, 7, "먼 글", "멀다."))
    fake_store.distances = {1: 0.4, 2: 0.6}

    message = call_search(build_tools(fake_table, member_id=7, settings=settings))

    assert [chunk.post_id for chunk in message.artifact] == [1]
    assert fake_store.searches[0][1] == 2


def test_search_tool_says_nothing_found_with_empty_artifact(fake_table, settings):
    message = call_search(build_tools(fake_table, member_id=7, settings=settings))

    assert (message.content, message.artifact, message.status) == (NO_CHUNKS_FOUND, [], "success")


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


def test_found_chunks_reads_only_successful_search_answers():
    chunk = FoundChunk(post_id=1, title="가", study_date=date(2026, 12, 1), text="가")

    def answer(name: str, status: str = "success") -> ToolMessage:
        return ToolMessage("", tool_call_id="c", name=name, status=status, artifact=[chunk])

    assert found_chunks(answer(SEARCH_TOOL)) == [chunk]
    assert found_chunks(answer(SEARCH_TOOL, "error")) == []
    assert found_chunks(answer("my_recent_tils")) == []
