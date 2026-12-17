import secrets
from typing import Annotated

from fastapi import Depends, Header, Request
from langchain_core.language_models import BaseChatModel

from til_ai.config import Settings, get_settings
from til_ai.errors import ErrorCode, ServiceError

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


def get_chat_model(request: Request) -> BaseChatModel:
    return request.app.state.chat_model


ChatModelDep = Annotated[BaseChatModel, Depends(get_chat_model)]
