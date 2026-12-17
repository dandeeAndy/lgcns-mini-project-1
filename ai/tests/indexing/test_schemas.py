from datetime import date

import pytest
from pydantic import ValidationError

from til_ai.indexing.schemas import IndexRequest

BODY = {
    "postId": 42,
    "memberId": 7,
    "title": "JPA 연관관계와 N+1",
    "category": "DB",
    "studyDate": "2026-12-03",
    "content": "## 문제\nN+1이 났다.",
}


def test_reads_camel_case_body():
    request = IndexRequest.model_validate(BODY)

    assert (request.post_id, request.member_id) == (42, 7)
    assert request.study_date == date(2026, 12, 3)


def test_strips_spaces_and_drops_nul_characters():
    request = IndexRequest.model_validate(
        {**BODY, "title": "  N+1\x00 정리 ", "content": " ## 문제\x00\n본문 "}
    )

    assert request.title == "N+1 정리"
    assert request.content == "## 문제\n본문"


@pytest.mark.parametrize(
    "change",
    [
        {"postId": 0},
        {"memberId": 2**63},
        {"postId": "42"},
        {"title": "가" * 101},
        {"title": "  "},
        {"category": ""},
        {"studyDate": "2026-13-01"},
        {"content": ""},
        {"content": "\x00 "},
        {"content": "가" * 20_001},
        {"memberId": None},
    ],
    ids=[
        "zero-post-id",
        "member-id-over-bigint",
        "post-id-as-string",
        "title-too-long",
        "blank-title",
        "empty-category",
        "bad-date",
        "empty-content",
        "nul-only-content",
        "content-too-long",
        "missing-member-id",
    ],
)
def test_rejects_values_outside_contract(change):
    with pytest.raises(ValidationError):
        IndexRequest.model_validate({**BODY, **change})
