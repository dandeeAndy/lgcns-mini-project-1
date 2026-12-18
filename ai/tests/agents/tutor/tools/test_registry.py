from datetime import date

import pytest
from langchain_core.utils.function_calling import convert_to_openai_tool

from til_ai.agents.tutor.schemas import Progress
from til_ai.agents.tutor.tools import registry
from til_ai.agents.tutor.tools.registry import TOOL_SPECS, build_tools
from til_ai.agents.tutor.tools.spec import ToolContext, ToolSpec

SEARCHING = Progress(step="searching", message="내 TIL에서 찾는 중…")


@pytest.fixture
def context(resources, settings) -> ToolContext:
    return ToolContext(
        member_id=7, today=date(2026, 12, 17), resources=resources, settings=settings
    )


def test_tutor_offers_three_tools_in_contract_order():
    assert [spec.name for spec in TOOL_SPECS] == [
        "search_my_tils",
        "my_recent_tils",
        "my_til_count_by_category",
    ]


def test_each_built_tool_has_its_spec_and_spec_name(context):
    built = build_tools(context)

    assert [item.spec for item in built] == list(TOOL_SPECS)
    assert [item.tool.name for item in built] == [spec.name for spec in TOOL_SPECS]


def test_build_tools_stops_when_tool_name_differs_from_spec(context, monkeypatch):
    [search, *rest] = TOOL_SPECS
    renamed = ToolSpec(
        name="search_everything", make=search.make, progress=search.progress, sources=search.sources
    )
    monkeypatch.setattr(registry, "TOOL_SPECS", (renamed, *rest))

    with pytest.raises(RuntimeError, match="search_everything"):
        registry.build_tools(context)


def test_no_tool_lets_model_choose_member(context):
    for item in build_tools(context):
        parameters = convert_to_openai_tool(item.tool)["function"]["parameters"]
        names = {name.lower().replace("_", "") for name in parameters.get("properties", {})}
        assert not names & {"memberid", "member", "userid", "user"}, item.tool.name


def test_every_tool_shows_searching_progress():
    assert [spec.progress for spec in TOOL_SPECS] == [SEARCHING] * len(TOOL_SPECS)
