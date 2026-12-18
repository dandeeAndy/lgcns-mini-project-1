from datetime import date
from typing import Annotated

from pydantic import BeforeValidator, StrictStr, StringConstraints

from til_ai.schemas import CamelModel, EntityId


def _drop_nul(value: object) -> object:
    """PostgreSQL TEXT는 NUL 문자를 받지 않으므로 검증 전에 지운다."""
    return value.replace("\x00", "") if isinstance(value, str) else value


Text = Annotated[
    StrictStr,
    StringConstraints(strip_whitespace=True, min_length=1),
    BeforeValidator(_drop_nul),
]


class IndexRequest(CamelModel):
    """`POST /internal/index` 본문. 필드 규칙은 `docs/api.md`의 색인 요청 표를 따른다."""

    post_id: EntityId
    member_id: EntityId
    title: Annotated[Text, StringConstraints(max_length=100)]
    category: Text
    study_date: date
    content: Annotated[Text, StringConstraints(max_length=20_000)]
