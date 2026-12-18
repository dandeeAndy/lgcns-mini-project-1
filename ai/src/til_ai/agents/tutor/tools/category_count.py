"""사용자가 지금까지 쓴 TIL을 과목별로 세는 Tool."""

from collections.abc import Sequence

from langchain_core.tools import BaseTool, tool

from til_ai.agents.tutor.schemas import SEARCHING
from til_ai.agents.tutor.tools.formatting import one_line
from til_ai.agents.tutor.tools.spec import ToolContext, ToolSpec
from til_ai.db.til_posts import CategoryCount

CATEGORY_COUNT_TOOL = "my_til_count_by_category"

NO_TILS_YET = "아직 쓴 TIL 없음"
"""글이 하나도 없을 때 모델에게 주는 글."""


def make_category_count_tool(context: ToolContext) -> BaseTool:
    """`context.member_id` 회원의 글을 과목별로 세는 Tool을 만든다."""

    @tool(CATEGORY_COUNT_TOOL, parse_docstring=True)
    async def my_til_count_by_category() -> str:
        """사용자가 지금까지 쓴 TIL 전체의 과목별 개수와 모든 글의 개수를 많은 순으로 읽는다.
        가장 많이 공부한 과목도 이 결과로 안다. 기간으로 거를 수 없다.
        글이 없는 과목은 목록에 나오지 않는다.
        """
        counts = await context.resources.til_posts.count_by_category(member_id=context.member_id)
        return category_counts_for_model(counts)

    return my_til_count_by_category


def category_counts_for_model(counts: Sequence[CategoryCount]) -> str:
    if not counts:
        return NO_TILS_YET
    total = sum(count.count for count in counts)
    lines = [f"- {one_line(count.category)}: {count.count}개" for count in counts]
    return "\n".join([f"지금까지 쓴 TIL 전체의 과목별 개수(모두 {total}개)", *lines])


SPEC = ToolSpec(name=CATEGORY_COUNT_TOOL, make=make_category_count_tool, progress=SEARCHING)
