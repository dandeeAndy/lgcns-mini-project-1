"""튜터 그래프의 상태."""

import operator
from typing import Annotated, Any, NotRequired

from langchain.agents import AgentState

from til_ai.agents.tutor.schemas import Source


class TutorState(AgentState[Any]):
    """`create_agent`의 기본 상태에 답의 출처를 더한다.

    Tool은 찾은 글을 `Command(update={"sources": [...]})`로 이 칸에 더한다. 모델의 답 하나에 든
    Tool 요청 여러 개가 더한 것은 끝난 순서가 아니라 Tool 요청 순서대로 합쳐진다. 같은 글이
    여러 번 들어 있을 수 있다.
    """

    sources: NotRequired[Annotated[list[Source], operator.add]]
