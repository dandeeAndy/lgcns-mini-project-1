from datetime import date

import pytest
from pydantic import ValidationError

from til_ai.agents.tutor.schemas import ChatRequest, ChatTurn, Delta, Done, Progress, Source


def test_chat_request_reads_camel_case_json_and_trims_question():
    request = ChatRequest.model_validate_json('{"memberId": 7, "question": "  N+1이 뭐야? "}')

    assert request.member_id == 7
    assert request.question == "N+1이 뭐야?"
    assert request.history == []


def test_chat_request_reads_history_in_order():
    request = ChatRequest.model_validate_json(
        '{"memberId": 7, "question": "해결법은?", "history": ['
        '{"role": "user", "content": "N+1이 뭐야?"},'
        '{"role": "assistant", "content": "연관 조회가 반복되는 문제입니다."}]}'
    )

    assert request.history == [
        ChatTurn(role="user", content="N+1이 뭐야?"),
        ChatTurn(role="assistant", content="연관 조회가 반복되는 문제입니다."),
    ]


@pytest.mark.parametrize(
    "body",
    [
        '{"memberId": 7, "question": "   "}',
        '{"memberId": 7}',
        '{"question": "N+1이 뭐야?"}',
        '{"memberId": "7", "question": "N+1이 뭐야?"}',
        '{"memberId": true, "question": "N+1이 뭐야?"}',
        '{"memberId": 7.5, "question": "N+1이 뭐야?"}',
        '{"memberId": 0, "question": "N+1이 뭐야?"}',
        '{"memberId": 7, "question": "Q", "history": [{"role": "system", "content": "x"}]}',
        '{"memberId": 7, "question": "Q", "history": [{"role": "user", "content": 1}]}',
        '{"memberId": 7, "question": "Q", "history": [{"role": "user"}]}',
    ],
    ids=[
        "blank-question",
        "no-question",
        "no-member-id",
        "string-id",
        "bool-id",
        "float-id",
        "zero-id",
        "unknown-role",
        "non-string-content",
        "no-content",
    ],
)
def test_chat_request_rejects_invalid_body(body):
    with pytest.raises(ValidationError):
        ChatRequest.model_validate_json(body)


def test_chat_request_leaves_question_length_to_the_agent():
    request = ChatRequest.model_validate({"memberId": 7, "question": "가" * 501})

    assert len(request.question) == 501


def test_done_writes_camel_case_json():
    done = Done(
        answer="12/03 TIL에 정리한 내용입니다.",
        sources=[Source(post_id=42, title="JPA 연관관계와 N+1", study_date=date(2026, 12, 3))],
    )

    assert done.model_dump(mode="json") == {
        "answer": "12/03 TIL에 정리한 내용입니다.",
        "sources": [{"postId": 42, "title": "JPA 연관관계와 N+1", "studyDate": "2026-12-03"}],
    }


def test_done_allows_empty_sources():
    done = Done(answer="N+1은 연관 조회가 반복되는 문제입니다.", sources=[])

    assert done.model_dump(mode="json")["sources"] == []


def test_each_event_names_its_sse_event():
    assert [Progress.event, Delta.event, Done.event] == ["progress", "delta", "done"]
    assert "event" not in Delta(text="안녕").model_dump()
