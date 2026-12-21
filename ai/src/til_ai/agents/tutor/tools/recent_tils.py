"""사용자가 최근 며칠 동안 쓴 TIL의 날짜·과목·제목을 읽는 Tool."""

from datetime import date, timedelta
from typing import Annotated

from langchain.tools import ToolRuntime
from langchain_core.tools import BaseTool, tool
from pydantic import Field

from til_ai.agents.tutor.context import TutorContext
from til_ai.agents.tutor.schemas import SEARCHING
from til_ai.agents.tutor.tools.formatting import one_line
from til_ai.config import TutorSettings
from til_ai.db.til_posts import StudiedTils, TilPosts

RECENT_TILS_TOOL = "my_recent_tils"

NO_TILS = "쓴 TIL 없음"
"""기간 안에 쓴 글이 없을 때 모델에게 주는 글의 끝. 앞에 기간을 붙인다."""

PARTIAL_LIST = (
    "아래 목록은 그 가운데 최근 {shown}개만 보여 준다. 개수와 과목별 개수는 기간 전체를 센 것이다."
)
"""목록을 상한에서 잘랐을 때 개수 줄 뒤에 붙이는 말.

모델이 목록의 일부만 보았다는 것을 결과만 읽고 알게 한다.
"""

CATEGORY_LINE = "과목별 개수"
"""기간 전체의 과목별 개수를 적는 줄의 머리."""


def make_recent_tils_tool(til_posts: TilPosts, limits: TutorSettings) -> BaseTool:
    """질문한 회원이 오늘까지 최근 며칠 동안 쓴 글을 읽는 Tool을 만든다.

    Tool은 실행할 때마다 회원 번호와 오늘을 실행 문맥(`TutorContext`)에서 읽고, 읽기 전에
    진행 표시를 내보낸다. 일수의 범위는 Tool 인자 스키마에 넣어, 범위 밖의 요청은 조회 전에
    모델에게 되돌아간다.
    """
    max_days = limits.recent_tils_max_days

    @tool(RECENT_TILS_TOOL, parse_docstring=True)
    async def my_recent_tils(
        days: Annotated[int, Field(ge=1, le=max_days)],
        *,
        runtime: ToolRuntime[TutorContext],
    ) -> str:
        """사용자가 최근 며칠 동안 쓴 TIL의 개수, 과목별 개수, 날짜·과목·제목 목록을 읽는다.
        날짜는 사용자가 글에 적은 공부한 날이다. 목록은 최신순이고, 길면 최근 글만 보여 준다.
        결과에 적힌 개수를 그대로 쓰고, 일부 날짜만 셀 때는 목록의 줄만 센다.

        Args:
            days: 오늘을 포함해 거슬러 볼 날 수. 오늘만이면 1, 최근 7일이면 7이다.
                이번 주·이번 달처럼 오늘로 끝나는 달력 기간은 그 첫날부터 오늘까지의 날 수다.
                기간이 오늘로 끝나지 않으면(예: 어제, 지난주) 그 기간의 첫날부터
                오늘까지를 덮는 값으로 읽고, 목록에서 그 기간의 날짜인 글만 골라 센다.
                최댓값보다 긴 기간은 최댓값으로 읽고, 그만큼만 보았다고 답에서 밝힌다.
        """
        runtime.stream_writer(SEARCHING)
        context = runtime.context
        since, until = context.recent_period(days)
        studied = await til_posts.studied_between(
            member_id=context.member_id,
            since=since,
            until=until,
            limit=limits.recent_tils_limit,
        )
        return studied_tils_for_model(since, until, studied)

    return my_recent_tils


def studied_tils_for_model(since: date, until: date, studied: StudiedTils) -> str:
    period = f"{since.isoformat()}~{until.isoformat()}"
    if not studied.items:
        return f"{period}에 {NO_TILS}"
    count = f"{studied.total}개"
    if len(studied.items) < studied.total:
        count += ". " + PARTIAL_LIST.format(shown=len(studied.items))
    by_category = ", ".join(
        f"{one_line(item.category)} {item.count}개" for item in studied.by_category
    )
    lines = [
        f"- {item.study_date.isoformat()}{_relative_day(item.study_date, until)} · "
        f"{one_line(item.category)} · {one_line(item.title)}"
        for item in studied.items
    ]
    return "\n".join([f"{period}에 쓴 TIL {count}", f"{CATEGORY_LINE}: {by_category}", *lines])


def _relative_day(day: date, today: date) -> str:
    """오늘과 어제 글에 표시를 붙인다. 모델이 오늘 쓴 글을 어제 글로 읽지 않게 한다."""
    if day == today:
        return "(오늘)"
    if day == today - timedelta(days=1):
        return "(어제)"
    return ""
