from enum import StrEnum

UNAVAILABLE_MESSAGE = "AI 서비스가 지금 응답할 수 없습니다."
RATE_LIMITED_MESSAGE = "OpenAI 호출 한도를 넘었습니다. 잠시 뒤 다시 시도해 주세요."


class ErrorCode(StrEnum):
    VALIDATION_FAILED = "VALIDATION_FAILED"
    QUESTION_TOO_LONG = "QUESTION_TOO_LONG"
    INTERNAL_UNAUTHORIZED = "INTERNAL_UNAUTHORIZED"
    NOT_FOUND = "NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    AI_RATE_LIMITED = "AI_RATE_LIMITED"
    AI_UNAVAILABLE = "AI_UNAVAILABLE"


class ServiceError(Exception):
    def __init__(self, code: ErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
