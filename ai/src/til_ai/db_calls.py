"""DB 호출 하나에 시간 제한을 걸고, 실패를 서비스 오류로 바꾸는 감싸기를 둔다.

DB 오류 문구에는 SQL과 넣으려던 값이 들어갈 수 있으므로, 로그에는 하던 일, 예외 종류,
드라이버의 오류 번호, ID만 남긴다.
"""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.exc import DBAPIError, SQLAlchemyError

from til_ai.errors import UNAVAILABLE_MESSAGE, ErrorCode, ServiceError

logger = logging.getLogger(__name__)


@asynccontextmanager
async def db_call(what: str, timeout_seconds: float, **ids: int) -> AsyncIterator[None]:
    """감싼 블록에 시간 제한을 걸고, 시간 초과와 DB 오류를 `AI_UNAVAILABLE`로 바꾼다.

    `what`은 로그에 남길 하던 일의 이름이다(예: "til_db 조회").
    """
    try:
        async with asyncio.timeout(timeout_seconds):
            yield
    except TimeoutError as exc:
        logger.warning("%s 시간 초과: %s초 (%s)", what, timeout_seconds, ids)
        raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE) from exc
    except (SQLAlchemyError, OSError) as exc:
        logger.warning("%s 실패: %s %s (%s)", what, type(exc).__name__, _error_codes(exc), ids)
        raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE) from exc


def _error_codes(exc: BaseException) -> dict[str, object]:
    """드라이버가 붙인 오류 번호만 꺼낸다(예: MariaDB 1045 계정 오류, 1142 권한 없음).

    오류 문구는 꺼내지 않는다. 문자열이 첫 인자인 예외는 번호가 None이 된다.
    """
    cause = exc.orig if isinstance(exc, DBAPIError) else exc
    args = getattr(cause, "args", ())
    errno = args[0] if args and isinstance(args[0], int) else None
    return {"errno": errno, "sqlstate": getattr(cause, "sqlstate", None)}
