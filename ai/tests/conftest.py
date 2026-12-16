from collections.abc import Callable

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient

from til_ai.config import Settings, get_settings
from til_ai.main import create_app

TEST_TOKEN = "test-internal-token"

ClientBuilder = Callable[..., TestClient]


@pytest.fixture
def internal_token() -> str:
    return TEST_TOKEN


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, ai_internal_token=TEST_TOKEN)


@pytest.fixture
def build_client(settings: Settings) -> ClientBuilder:
    def build(*routers: APIRouter, app_settings: Settings | None = None) -> TestClient:
        app = create_app()
        for router in routers:
            app.include_router(router)
        app.dependency_overrides[get_settings] = lambda: app_settings or settings
        return TestClient(app, raise_server_exceptions=False)

    return build


@pytest.fixture
def client(build_client: ClientBuilder) -> TestClient:
    return build_client()
