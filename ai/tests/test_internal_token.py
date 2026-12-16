from fastapi import APIRouter, Depends

from til_ai.api.dependencies import verify_internal_token
from til_ai.config import Settings

UNAUTHORIZED = {"code": "INTERNAL_UNAUTHORIZED", "message": "내부 호출 토큰이 맞지 않습니다."}

internal_router = APIRouter(prefix="/internal", dependencies=[Depends(verify_internal_token)])


@internal_router.get("/ping")
def ping() -> dict[str, str]:
    return {"pong": "ok"}


def test_rejects_missing_token(build_client):
    res = build_client(internal_router).get("/internal/ping")
    assert res.status_code == 401
    assert res.json() == UNAUTHORIZED


def test_rejects_wrong_token(build_client):
    res = build_client(internal_router).get("/internal/ping", headers={"X-Internal-Token": "wrong"})
    assert res.status_code == 401
    assert res.json() == UNAUTHORIZED


def test_rejects_non_ascii_token(build_client):
    res = build_client(internal_router).get(
        "/internal/ping", headers={"X-Internal-Token": "토큰".encode()}
    )
    assert res.status_code == 401
    assert res.json() == UNAUTHORIZED


def test_rejects_all_when_server_token_is_empty(build_client):
    client = build_client(
        internal_router, app_settings=Settings(_env_file=None, ai_internal_token="")
    )
    res = client.get("/internal/ping", headers={"X-Internal-Token": "anything"})
    assert res.status_code == 401
    assert res.json() == UNAUTHORIZED


def test_accepts_right_token(build_client, internal_token):
    res = build_client(internal_router).get(
        "/internal/ping", headers={"X-Internal-Token": internal_token}
    )
    assert res.status_code == 200
