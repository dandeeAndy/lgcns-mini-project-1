from datetime import date

import pytest

from til_ai.agents.tutor.tools.spec import ToolContext

TODAY = date(2026, 12, 17)


@pytest.mark.parametrize(
    ("days", "since"),
    [(1, date(2026, 12, 17)), (7, date(2026, 12, 11)), (90, date(2026, 9, 19))],
    ids=["today", "week", "max"],
)
def test_recent_period_counts_today_as_first_day(resources, settings, days, since):
    context = ToolContext(member_id=7, today=TODAY, resources=resources, settings=settings)

    assert context.recent_period(days) == (since, TODAY)
