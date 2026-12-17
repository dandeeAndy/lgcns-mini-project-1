import asyncio
import logging

import pytest
from sqlalchemy import event
from sqlalchemy.exc import OperationalError

from til_ai.db import connection
from til_ai.db.connection import open_til_db, readonly_account_problem, til_db_url


class StopBeforeNetwork(Exception):
    """드라이버가 접속하기 직전에 멈추려고 던지는 예외."""


def test_url_uses_readonly_account_and_utf8mb4(readonly_settings):
    url = til_db_url(readonly_settings())

    assert url.drivername == "mysql+aiomysql"
    assert (url.username, url.password) == ("til_reader", "p@ss:w/rd")
    assert (url.host, url.port, url.database) == ("mariadb", 3307, "til_db")
    assert dict(url.query) == {"charset": "utf8mb4"}
    assert "p@ss" not in url.render_as_string(hide_password=True)


def test_driver_receives_account_charset_and_connect_timeout(readonly_settings):
    attempts: list[dict] = []

    async def first_connect() -> None:
        async with open_til_db(readonly_settings(til_db_timeout_seconds=1.5)) as engine:

            @event.listens_for(engine.sync_engine, "do_connect")
            def capture(dialect, conn_rec, cargs, cparams):
                attempts.append(dict(cparams))
                raise StopBeforeNetwork

            async with engine.connect():
                pass

    with pytest.raises(StopBeforeNetwork):
        asyncio.run(first_connect())

    params = attempts[0]
    assert (params["user"], params["password"]) == ("til_reader", "p@ss:w/rd")
    assert (params["host"], params["port"], params["db"]) == ("mariadb", 3307, "til_db")
    assert (params["charset"], params["connect_timeout"]) == ("utf8mb4", 1.5)


def test_pool_autocommits_checks_connections_and_bounds_waiting(monkeypatch, readonly_settings):
    captured: dict = {}
    real_create = connection.create_async_engine

    def spy_create(url, **kwargs):
        captured.update(kwargs)
        return real_create(url, **kwargs)

    monkeypatch.setattr(connection, "create_async_engine", spy_create)

    async def open_once() -> None:
        async with open_til_db(readonly_settings(til_db_timeout_seconds=1.5)):
            pass

    asyncio.run(open_once())

    assert captured["pool_pre_ping"] is True
    assert captured["pool_timeout"] == 1.5
    assert captured["isolation_level"] == "AUTOCOMMIT"
    assert captured["skip_autocommit_rollback"] is True


def test_open_does_not_connect_until_first_query(readonly_settings):
    reached: list[str] = []
    settings = readonly_settings(til_db_host="127.0.0.1", til_db_port=1)

    async def open_then_query() -> None:
        async with open_til_db(settings) as engine:
            reached.append("opened")
            async with engine.connect():
                pass

    with pytest.raises(OperationalError):
        asyncio.run(open_then_query())

    assert reached == ["opened"]


@pytest.mark.parametrize(
    ("username", "password", "problem"),
    [
        ("til_reader", "p@ss:w/rd", None),
        ("", "p@ss:w/rd", "비어 있습니다"),
        ("til_reader", "", "비어 있습니다"),
        (None, None, "비어 있습니다"),
        ("til_reader", "비밀번호", "영문·숫자·기호가 아닌 글자"),
    ],
    ids=["usable", "no-username", "no-password", "none", "non-ascii-password"],
)
def test_readonly_account_problem(username, password, problem):
    found = readonly_account_problem(username, password)

    assert found is None if problem is None else problem in found


@pytest.mark.parametrize(
    ("account", "warnings"),
    [
        ({}, 0),
        ({"til_db_readonly_username": ""}, 1),
        ({"til_db_readonly_password": ""}, 1),
        ({"til_db_readonly_password": "비밀번호"}, 1),
    ],
    ids=["account-set", "no-username", "no-password", "non-ascii-password"],
)
def test_open_warns_once_when_account_is_unusable_but_still_opens(
    readonly_settings, caplog, account, warnings
):
    async def open_once() -> None:
        async with open_til_db(readonly_settings(**account)):
            pass

    with caplog.at_level(logging.WARNING):
        asyncio.run(open_once())

    found = [record for record in caplog.records if record.name == connection.__name__]
    assert len(found) == warnings
    assert all("TIL_DB_READONLY" in record.getMessage() for record in found)
