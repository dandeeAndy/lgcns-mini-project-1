from dataclasses import replace
from datetime import date

import pytest

from til_ai.config import Settings
from til_ai.retrieval.chunking import TilPost, build_splitter, split_post

HEAD = "[JPA 연관관계와 N+1 / 2026-12-03]\n"

POST = TilPost(
    post_id=42,
    member_id=7,
    title="JPA 연관관계와 N+1",
    category="DB",
    study_date=date(2026, 12, 3),
    content="## 문제\n지연 로딩한 연관 엔티티를 반복문에서 읽으면 쿼리가 N번 더 나간다.",
)

LONG_CONTENT = "\n\n".join(
    f"## {n}번째 정리\n" + "fetch join과 batch size를 비교했다. " * 12 for n in range(1, 6)
)


@pytest.fixture
def splitter():
    return build_splitter(Settings(_env_file=None))


def test_short_post_becomes_one_chunk_with_head_and_five_metadata(splitter):
    chunks = split_post(POST, splitter)

    assert len(chunks) == 1
    assert chunks[0].page_content == HEAD + POST.content
    assert chunks[0].metadata == {
        "member_id": 7,
        "post_id": 42,
        "title": "JPA 연관관계와 N+1",
        "study_date": "2026-12-03",
        "category": "DB",
    }


def test_every_chunk_of_long_post_starts_with_head(splitter):
    chunks = split_post(replace(POST, content=LONG_CONTENT), splitter)

    assert len(chunks) > 1
    assert all(chunk.page_content.startswith(HEAD) for chunk in chunks)
    assert all(len(chunk.page_content) - len(HEAD) <= 600 for chunk in chunks)


def test_long_post_is_split_at_markdown_headings(splitter):
    chunks = split_post(replace(POST, content=LONG_CONTENT), splitter)

    assert all(chunk.page_content.removeprefix(HEAD).startswith("## ") for chunk in chunks)


def test_chunks_do_not_share_metadata(splitter):
    chunks = split_post(replace(POST, content=LONG_CONTENT), splitter)

    chunks[0].metadata["title"] = "바뀐 제목"

    assert chunks[1].metadata["title"] == "JPA 연관관계와 N+1"


def test_blank_content_gives_no_chunks(splitter):
    assert split_post(replace(POST, content=" \n\n "), splitter) == []


def test_splitter_follows_chunk_size_setting():
    small = build_splitter(Settings(_env_file=None, chunk_size=200, chunk_overlap=20))

    chunks = split_post(replace(POST, content=LONG_CONTENT), small)

    assert all(len(chunk.page_content) - len(HEAD) <= 200 for chunk in chunks)
    assert len(chunks) > len(
        split_post(replace(POST, content=LONG_CONTENT), build_splitter(Settings(_env_file=None)))
    )
