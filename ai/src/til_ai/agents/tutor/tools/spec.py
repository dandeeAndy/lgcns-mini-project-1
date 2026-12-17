"""학습 튜터 Tool 하나를 정의하는 틀과, 요청마다 Tool을 만들 때 넘기는 값."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta

from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool

from til_ai.agents.tutor.resources import TutorResources
from til_ai.agents.tutor.schemas import Progress, Source
from til_ai.config import Settings


@dataclass(frozen=True)
class ToolContext:
    """요청 하나의 Tool을 만들 때 넘기는 값.

    `member_id`는 Spring이 보낸 요청에서만 오고, 모델이 채우는 Tool 인자에는 들어가지 않는다.
    `today`는 튜터 시간대의 오늘이고, 같은 요청의 프롬프트에 적은 오늘과 같은 값이다.
    """

    member_id: int
    today: date
    resources: TutorResources
    settings: Settings

    def recent_period(self, days: int) -> tuple[date, date]:
        """오늘을 포함한 최근 `days`일의 첫날과 마지막 날(오늘)."""
        return self.today - timedelta(days=days - 1), self.today


def no_sources(result: ToolMessage) -> list[Source]:
    return []


@dataclass(frozen=True)
class ToolSpec:
    """Tool 하나의 이름과, 반복문이 그 Tool에 대해 알아야 할 것.

    `make`는 요청마다 그 회원의 기록만 읽는 Tool을 만들고, 만든 Tool의 이름은 `name`과 같다.
    반복문은 Tool을 실행하기 직전에 `progress`를 보내고, 실행 결과에서 `sources`로
    답의 출처를 꺼낸다.
    """

    name: str
    make: Callable[[ToolContext], BaseTool]
    progress: Progress
    sources: Callable[[ToolMessage], list[Source]] = no_sources


@dataclass(frozen=True)
class BuiltTool:
    """요청 하나를 위해 만든 Tool과 그 Tool의 정의."""

    spec: ToolSpec
    tool: BaseTool
