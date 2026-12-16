from datetime import date
from typing import Annotated, ClassVar

from pydantic import BaseModel, ConfigDict, StrictInt, StringConstraints
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel, validate_by_name=True, serialize_by_alias=True
    )


class ChatRequest(CamelModel):
    member_id: StrictInt
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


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
