from datetime import date
from typing import Annotated, ClassVar, Literal

from pydantic import Field, StrictStr, StringConstraints

from til_ai.schemas import CamelModel, EntityId


class ChatTurn(CamelModel):
    """같은 채팅방의 지난 질문(`user`)이나 튜터 답(`assistant`) 하나."""

    role: Literal["user", "assistant"]
    content: StrictStr


class ChatRequest(CamelModel):
    member_id: EntityId
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    history: list[ChatTurn] = Field(default_factory=list)


class Source(CamelModel):
    post_id: int
    title: str
    study_date: date


class Progress(CamelModel):
    event: ClassVar[str] = "progress"

    step: str
    message: str


class Delta(CamelModel):
    event: ClassVar[str] = "delta"

    text: str


class Done(CamelModel):
    event: ClassVar[str] = "done"

    answer: str
    sources: list[Source]


TutorEvent = Progress | Delta | Done


GENERATING = Progress(step="generating", message="답을 만드는 중…")
SEARCHING = Progress(step="searching", message="내 TIL에서 찾는 중…")
