from langchain_core.utils.function_calling import convert_to_openai_tool

from til_ai.agents.tutor.tools.registry import build_tools


def test_tutor_offers_three_tools_in_contract_order(resources, settings):
    assert [tool.name for tool in build_tools(resources, settings)] == [
        "search_my_tils",
        "my_recent_tils",
        "my_til_count_by_category",
    ]


def test_no_tool_lets_model_choose_member(resources, settings):
    for tool in build_tools(resources, settings):
        parameters = convert_to_openai_tool(tool)["function"]["parameters"]
        names = {name.lower().replace("_", "") for name in parameters.get("properties", {})}
        assert not names & {"memberid", "member", "userid", "user", "runtime"}, tool.name
