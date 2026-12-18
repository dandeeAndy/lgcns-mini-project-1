"""여러 패키지가 함께 쓰는 요청·응답 모델의 바탕 타입.

구체적인 요청·이벤트 모델은 그것을 쓰는 에이전트나 패키지의 `schemas.py`에 둔다.
"""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StrictInt
from pydantic.alias_generators import to_camel

BIGINT_MAX = 2**63 - 1


class CamelModel(BaseModel):
    """Spring과 주고받는 JSON처럼 필드 이름을 camelCase로 읽고 쓰는 모델의 바탕."""

    model_config = ConfigDict(
        alias_generator=to_camel, validate_by_name=True, serialize_by_alias=True
    )


EntityId = Annotated[StrictInt, Field(ge=1, le=BIGINT_MAX)]
"""Spring이 MariaDB BIGINT로 만든 회원·글 번호."""
