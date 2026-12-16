from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from til_ai.api.deps import verify_internal_token
from til_ai.config import Settings, get_settings


@pytest.fixture
def guarded_client(settings: Settings) -> TestClient:
    app = FastAPI()

    @app.get("/internal/ping")
    def ping(_: Annotated[None, Depends(verify_internal_token)]) -> dict[str, str]:
        return {"pong": "ok"}

    app.dependency_overrides[get_settings] = lambda: settings
    return TestClient(app)


def test_rejects_missing_token(guarded_client):
    assert guarded_client.get("/internal/ping").status_code == 401


def test_rejects_wrong_token(guarded_client):
    res = guarded_client.get("/internal/ping", headers={"X-Internal-Token": "wrong"})
    assert res.status_code == 401


def test_accepts_right_token(guarded_client, internal_token):
    res = guarded_client.get("/internal/ping", headers={"X-Internal-Token": internal_token})
    assert res.status_code == 200
