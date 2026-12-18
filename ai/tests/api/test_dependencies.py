import asyncio
import re
from datetime import timedelta

import pytest
from fastapi import APIRouter, Depends
from fastapi.routing import APIRoute, iter_route_contexts

from til_ai.api.dependencies import get_now, verify_internal_token
from til_ai.config import Settings
from til_ai.main import create_app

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


PUBLIC_ROUTES = {("GET", "/health")}

PROTECTED_ROUTES = [
    (method, route.path)
    for route in iter_route_contexts(create_app().routes)
    if isinstance(route.route, APIRoute)
    for method in sorted(route.methods)
    if (method, route.path) not in PUBLIC_ROUTES
]


def test_protected_routes_include_internal_api():
    # PROTECTED_ROUTES가 비면 아래 parametrize 테스트는 실패하지 않고 건너뛴다.
    assert {
        ("POST", "/internal/chat"),
        ("POST", "/internal/index"),
        ("DELETE", "/internal/index/{post_id}"),
    } <= set(PROTECTED_ROUTES)


@pytest.mark.parametrize(("method", "path"), PROTECTED_ROUTES)
def test_every_route_except_health_requires_token(client, method, path):
    res = client.request(method, re.sub(r"\{[^}]+\}", "1", path))

    assert res.status_code == 401
    assert res.json() == UNAUTHORIZED


def test_now_is_utc_time_with_timezone():
    now = asyncio.run(get_now())

    assert now.utcoffset() == timedelta(0)
