"""사용자가 지금까지 쓴 TIL을 과목별로 세는 Tool."""

from collections.abc import Sequence

from langchain.tools import ToolRuntime
from langchain_core.tools import BaseTool, tool

from til_ai.agents.tutor.context import TutorContext
from til_ai.agents.tutor.schemas import SEARCHING
from til_ai.agents.tutor.tools.formatting import one_line
from til_ai.db.til_posts import CategoryCount, TilPosts

CATEGORY_COUNT_TOOL = "my_til_count_by_category"

NO_TILS_YET = "아직 쓴 TIL 없음"
"""글이 하나도 없을 때 모델에게 주는 글."""

CONTENT_HINT = (
    "개수만 물었으면 이 결과로 답한다. 과목의 글 내용을 물었으면 과목 이름으로 search_my_tils를 "
    "부르지 않는다(조각에는 과목 이름이 없다). my_recent_tils로 그 과목 글의 제목을 읽고, "
    "그 제목으로 search_my_tils를 부른다."
)
"""과목별 개수 뒤에 붙이는 말. 모델이 과목의 내용을 찾으려고 과목 이름으로 검색하지 않게 한다."""


def make_category_count_tool(til_posts: TilPosts) -> BaseTool:
    """질문한 회원의 글을 과목별로 세는 Tool을 만든다.

    Tool은 실행할 때마다 회원 번호를 실행 문맥(`TutorContext`)에서 읽고, 세기 전에 진행 표시를
    내보낸다.
    """

    @tool(CATEGORY_COUNT_TOOL, parse_docstring=True)
    async def my_til_count_by_category(*, runtime: ToolRuntime[TutorContext]) -> str:
        """사용자가 지금까지 쓴 TIL 전체의 과목별 개수와 모든 글의 개수를 많은 순으로 읽는다.
        가장 많이 공부한 과목도 이 결과로 안다. 기간으로 거를 수 없다.
        글이 없는 과목은 목록에 나오지 않는다. 과목의 글 내용은 이 결과에 없다.
        """
        runtime.stream_writer(SEARCHING)
        counts = await til_posts.count_by_category(member_id=runtime.context.member_id)
        return category_counts_for_model(counts)

    return my_til_count_by_category


def category_counts_for_model(counts: Sequence[CategoryCount]) -> str:
    if not counts:
        return NO_TILS_YET
    total = sum(count.count for count in counts)
    lines = [f"- {one_line(count.category)}: {count.count}개" for count in counts]
    return "\n".join([f"지금까지 쓴 TIL 전체의 과목별 개수(모두 {total}개)", *lines, CONTENT_HINT])
