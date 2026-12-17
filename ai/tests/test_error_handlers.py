import logging

from fastapi import APIRouter
from pydantic import BaseModel, Field

from til_ai.api.exception_handlers import STATUS_BY_CODE
from til_ai.errors import ErrorCode, ServiceError

router = APIRouter()


class EchoRequest(BaseModel):
    question: str = Field(max_length=5)


@router.post("/echo")
def echo(body: EchoRequest) -> dict[str, str]:
    return {"question": body.question}


@router.get("/rate-limited")
def rate_limited() -> None:
    raise ServiceError(ErrorCode.AI_RATE_LIMITED, "질문이 몰려 잠시 후 다시 시도해 주세요.")


@router.get("/boom")
def boom() -> None:
    raise RuntimeError("unexpected")


def test_every_error_code_has_status():
    assert set(STATUS_BY_CODE) == set(ErrorCode)


def test_service_error_uses_mapped_status(build_client):
    res = build_client(router).get("/rate-limited")
    assert res.status_code == 429
    assert res.json() == {
        "code": "AI_RATE_LIMITED",
        "message": "질문이 몰려 잠시 후 다시 시도해 주세요.",
    }


def test_validation_error_becomes_400(build_client):
    res = build_client(router).post("/echo", json={})
    assert res.status_code == 400
    assert res.json() == {"code": "VALIDATION_FAILED", "message": "요청 값을 확인해 주세요."}


def test_validation_log_has_location_but_not_input(build_client, caplog):
    with caplog.at_level(logging.WARNING):
        build_client(router).post("/echo", json={"question": "TIL 본문은 로그에 남기지 않는다"})
    assert "question" in caplog.text
    assert "string_too_long" in caplog.text
    assert "TIL 본문" not in caplog.text


def test_unknown_path_returns_not_found(client):
    res = client.get("/no-such-path")
    assert res.status_code == 404
    assert res.json() == {"code": "NOT_FOUND", "message": "요청한 경로가 없습니다."}


def test_wrong_method_returns_method_not_allowed(client):
    res = client.post("/health")
    assert res.status_code == 405
    assert res.json() == {"code": "METHOD_NOT_ALLOWED", "message": "허용하지 않는 메서드입니다."}


def test_unexpected_error_returns_ai_unavailable(build_client):
    res = build_client(router).get("/boom")
    assert res.status_code == 503
    assert res.json() == {
        "code": "AI_UNAVAILABLE",
        "message": "AI 서비스가 지금 응답할 수 없습니다.",
    }
