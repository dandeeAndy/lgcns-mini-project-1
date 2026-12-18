"""가짜 객체가 진짜와 같은 모양인지 본다. 어긋나면 가짜를 쓰는 테스트가 거짓으로 통과한다."""

import inspect

import pytest
from fakes import FakeTilPosts

from til_ai.db.til_posts import TilPosts


def _public_coroutines(cls: type) -> set[str]:
    return {
        name
        for name, _ in inspect.getmembers(cls, inspect.iscoroutinefunction)
        if not name.startswith("_")
    }


def test_fake_til_posts_has_every_public_reader():
    assert _public_coroutines(FakeTilPosts) == _public_coroutines(TilPosts)


@pytest.mark.parametrize("name", sorted(_public_coroutines(TilPosts)))
def test_fake_til_posts_matches_real_signature(name):
    assert inspect.signature(getattr(FakeTilPosts, name)) == inspect.signature(
        getattr(TilPosts, name)
    )
