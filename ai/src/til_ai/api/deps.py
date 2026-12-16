import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from til_ai.config import Settings, get_settings


def verify_internal_token(
    settings: Annotated[Settings, Depends(get_settings)],
    x_internal_token: Annotated[str | None, Header()] = None,
) -> None:
    expected = settings.ai_internal_token.get_secret_value()
    if (
        not expected
        or not x_internal_token
        or not secrets.compare_digest(x_internal_token, expected)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INTERNAL_UNAUTHORIZED", "message": "내부 호출 토큰이 맞지 않습니다."},
        )
