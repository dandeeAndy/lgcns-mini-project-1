import asyncio
import logging

import pytest
from sqlalchemy.exc import OperationalError

from til_ai.db_calls import db_call
from til_ai.errors import ErrorCode, ServiceError

SECRET_TEXT = "비밀번호는 여기 적지 않는다"


@pytest.mark.parametrize(
    ("error", "codes"),
    [
        (
            OperationalError("SELECT secret", {"value": SECRET_TEXT}, Exception(1142, SECRET_TEXT)),
            "{'errno': 1142, 'sqlstate': None}",
        ),
        (ConnectionRefusedError(SECRET_TEXT), "{'errno': None, 'sqlstate': None}"),
    ],
    ids=["db-error", "network-error"],
)
def test_turns_db_failures_into_unavailable_with_codes_but_no_values(error, codes, caplog):
    async def call() -> None:
        async with db_call("til_db 조회", 1.0, member_id=7):
            raise error

    with caplog.at_level(logging.WARNING), pytest.raises(ServiceError) as caught:
        asyncio.run(call())

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert f"til_db 조회 실패: {type(error).__name__} {codes}" in caplog.text
    assert "'member_id': 7" in caplog.text
    assert SECRET_TEXT not in caplog.text


def test_stops_slow_call(caplog):
    async def call() -> None:
        async with db_call("til_db 조회", 0.01, member_id=7):
            await asyncio.sleep(1)

    with caplog.at_level(logging.WARNING), pytest.raises(ServiceError) as caught:
        asyncio.run(call())

    assert caught.value.code is ErrorCode.AI_UNAVAILABLE
    assert "til_db 조회 시간 초과: 0.01초" in caplog.text
    assert "'member_id': 7" in caplog.text


def test_outer_cancel_passes_through_as_cancel():
    async def call() -> None:
        async with db_call("til_db 조회", 5.0, member_id=7):
            await asyncio.sleep(5)

    async def cancel_from_outside() -> None:
        task = asyncio.create_task(call())
        await asyncio.sleep(0.01)
        task.cancel()
        await task

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(cancel_from_outside())


@pytest.mark.parametrize(
    "error",
    [ValueError("잘못된 인자"), ServiceError(ErrorCode.AI_RATE_LIMITED, "한도")],
    ids=["programming-error", "service-error"],
)
def test_leaves_other_errors_as_they_are(error):
    async def call() -> None:
        async with db_call("til_db 조회", 1.0):
            raise error

    with pytest.raises(type(error)) as caught:
        asyncio.run(call())

    assert caught.value is error
