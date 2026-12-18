import secrets
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Header, Request
from langchain_core.language_models import BaseChatModel

from til_ai.agents.tutor.resources import TutorResources
from til_ai.config import Settings, get_settings
from til_ai.errors import ErrorCode, ServiceError
from til_ai.retrieval.vector_store import ChunkTable

AppSettingsDep = Annotated[Settings, Depends(get_settings)]


def verify_internal_token(
    settings: AppSettingsDep,
    x_internal_token: Annotated[str | None, Header()] = None,
) -> None:
    expected = settings.ai_internal_token.get_secret_value()
    if (
        not expected
        or not x_internal_token
        or not secrets.compare_digest(x_internal_token.encode(), expected.encode())
    ):
        raise ServiceError(ErrorCode.INTERNAL_UNAUTHORIZED, "내부 호출 토큰이 맞지 않습니다.")


async def get_chat_model(request: Request) -> BaseChatModel:
    return request.app.state.chat_model


ChatModelDep = Annotated[BaseChatModel, Depends(get_chat_model)]


async def get_chunk_table(request: Request) -> ChunkTable:
    return request.app.state.chunk_table


ChunkTableDep = Annotated[ChunkTable, Depends(get_chunk_table)]


async def get_tutor_resources(request: Request) -> TutorResources:
    return request.app.state.tutor_resources


TutorResourcesDep = Annotated[TutorResources, Depends(get_tutor_resources)]


async def get_now() -> datetime:
    """요청을 받은 시각. 테스트는 이 의존성을 바꿔 시각을 고정한다."""
    return datetime.now(UTC)


NowDep = Annotated[datetime, Depends(get_now)]
