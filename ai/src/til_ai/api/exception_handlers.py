import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from til_ai.errors import ErrorCode, ServiceError

logger = logging.getLogger(__name__)

STATUS_BY_CODE: dict[ErrorCode, int] = {
    ErrorCode.VALIDATION_FAILED: 400,
    ErrorCode.QUESTION_TOO_LONG: 400,
    ErrorCode.INTERNAL_UNAUTHORIZED: 401,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.METHOD_NOT_ALLOWED: 405,
    ErrorCode.AI_RATE_LIMITED: 429,
    ErrorCode.AI_UNAVAILABLE: 503,
}

_CODE_BY_HTTP_STATUS: dict[int, tuple[ErrorCode, str]] = {
    404: (ErrorCode.NOT_FOUND, "요청한 경로가 없습니다."),
    405: (ErrorCode.METHOD_NOT_ALLOWED, "허용하지 않는 메서드입니다."),
}


UNEXPECTED_ERROR_MESSAGE = "AI 서비스가 지금 응답할 수 없습니다."


class ErrorBody(BaseModel):
    code: ErrorCode
    message: str


def _error_response(code: ErrorCode, message: str, status_code: int | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code or STATUS_BY_CODE[code],
        content=ErrorBody(code=code, message=message).model_dump(mode="json"),
    )


async def _handle_service_error(_: Request, exc: ServiceError) -> JSONResponse:
    return _error_response(exc.code, exc.message)


async def _handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    problems = [{"loc": error["loc"], "type": error["type"]} for error in exc.errors()]
    logger.warning("요청 검증 실패: %s", problems)
    return _error_response(ErrorCode.VALIDATION_FAILED, "요청 값을 확인해 주세요.")


async def _handle_http_exception(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    if exc.status_code in _CODE_BY_HTTP_STATUS:
        code, message = _CODE_BY_HTTP_STATUS[exc.status_code]
        return _error_response(code, message)
    code = ErrorCode.AI_UNAVAILABLE if exc.status_code >= 500 else ErrorCode.VALIDATION_FAILED
    return _error_response(code, str(exc.detail), status_code=exc.status_code)


async def _handle_unexpected_error(_: Request, __: Exception) -> JSONResponse:
    return _error_response(ErrorCode.AI_UNAVAILABLE, UNEXPECTED_ERROR_MESSAGE)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ServiceError, _handle_service_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(Exception, _handle_unexpected_error)
