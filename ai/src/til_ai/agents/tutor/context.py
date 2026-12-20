"""질문 하나를 처리하는 동안 튜터 그래프의 실행 문맥으로 넘기는 값."""

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class TutorContext:
    """`run()`이 질문마다 튜터 그래프를 실행할 때 `context`로 넘기는 값.

    시스템 프롬프트 미들웨어는 `request.runtime.context`로, Tool은 `runtime.context`로 이 값을
    읽는다. `member_id`는 Spring이 보낸 요청에서만 오고, 모델이 채우는 Tool 인자에는 들어가지
    않는다. `today`는 튜터 시간대의 오늘이라, 프롬프트와 Tool이 같은 날을 쓴다.
    """

    member_id: int
    today: date

    def recent_period(self, days: int) -> tuple[date, date]:
        """오늘을 포함한 최근 `days`일의 첫날과 마지막 날(오늘)."""
        return self.today - timedelta(days=days - 1), self.today
