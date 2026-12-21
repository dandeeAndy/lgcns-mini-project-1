import json
from datetime import UTC, date, datetime

import fastapi.routing
import httpx
import pytest
from langchain_core.exceptions import ModelRateLimitError
from sqlalchemy.exc import OperationalError

from til_ai.agents.tutor.prompt import build_messages, system_prompt
from til_ai.api.dependencies import get_now
from til_ai.retrieval.chunking import TilPost

QUESTION = "N+1이 뭐야?"
GENERATING = ("progress", {"step": "generating", "message": "답을 만드는 중…"})
UNAUTHORIZED = {"code": "INTERNAL_UNAUTHORIZED", "message": "내부 호출 토큰이 맞지 않습니다."}
INVALID = {"code": "VALIDATION_FAILED", "message": "요청 값을 확인해 주세요."}
TOO_LONG = {"code": "QUESTION_TOO_LONG", "message": "질문은 500자 이하로 입력해 주세요."}


@pytest.fixture
def post_chat(client, internal_token):
    def send(body: object) -> httpx.Response:
        return client.post(
            "/internal/chat", json=body, headers={"X-Internal-Token": internal_token}
        )

    return send


def read_events(res: httpx.Response) -> list[tuple[str, dict]]:
    """SSE 본문을 (event, data) 목록으로 읽는다. `: ping` 같은 주석 줄은 건너뛴다."""
    events = []
    for block in res.text.split("\n\n"):
        lines = [line for line in block.splitlines() if not line.startswith(":")]
        if lines:
            fields = dict(line.split(": ", 1) for line in lines)
            events.append((fields["event"], json.loads(fields["data"])))
    return events


def test_streams_progress_then_deltas_then_done(post_chat, spy_model):
    spy_model.replies = [["N+1은 ", "문제입니다."]]

    res = post_chat({"memberId": 7, "question": f"  {QUESTION} "})

    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/event-stream")
    assert res.text.endswith("\n\n")
    assert read_events(res) == [
        GENERATING,
        ("delta", {"text": "N+1은 "}),
        ("delta", {"text": "문제입니다."}),
        ("done", {"answer": "N+1은 문제입니다.", "sources": []}),
    ]
    today = date(2026, 12, 17)
    assert spy_model.received == [[system_prompt(today), *build_messages(QUESTION, [])]]


def test_streams_search_progress_and_camel_case_sources_once(post_chat, spy_model, fake_store):
    fake_store.add_post(
        TilPost(
            post_id=42,
            member_id=7,
            title="JPA와 N+1",
            category="DB",
            study_date=date(2026, 12, 3),
            content="## 해결\nfetch join\n\n## 더\n" + "batch size를 썼다. " * 60,
        )
    )
    call = {"name": "search_my_tils", "args": {"query": "N+1"}, "id": "call_1"}
    spy_model.replies = [[call], ["fetch join으로 풀었어요."]]

    res = post_chat({"memberId": 7, "question": QUESTION})

    assert read_events(res) == [
        GENERATING,
        ("progress", {"step": "searching", "message": "내 TIL에서 찾는 중…"}),
        GENERATING,
        ("delta", {"text": "fetch join으로 풀었어요."}),
        (
            "done",
            {
                "answer": "fetch join으로 풀었어요.",
                "sources": [{"postId": 42, "title": "JPA와 N+1", "studyDate": "2026-12-03"}],
            },
        ),
    ]


def test_reads_recent_tils_of_requested_member_on_request_day(post_chat, spy_model, fake_til_posts):
    call = {"name": "my_recent_tils", "args": {"days": 7}, "id": "call_1"}
    spy_model.replies = [[call], ["2개를 썼어요."]]

    res = post_chat({"memberId": 8, "question": "최근 7일 동안 뭐 썼어?"})

    assert read_events(res) == [
        GENERATING,
        ("progress", {"step": "searching", "message": "내 TIL에서 찾는 중…"}),
        GENERATING,
        ("delta", {"text": "2개를 썼어요."}),
        ("done", {"answer": "2개를 썼어요.", "sources": []}),
    ]
    [(_, args)] = fake_til_posts.calls
    assert (args["member_id"], args["since"], args["until"]) == (
        8,
        date(2026, 12, 11),
        date(2026, 12, 17),
    )


def test_counts_days_on_seoul_date_of_request_time(
    client, internal_token, spy_model, fake_til_posts
):
    client.app.dependency_overrides[get_now] = lambda: datetime(2025, 2, 28, 16, 30, tzinfo=UTC)
    spy_model.replies = [[{"name": "my_recent_tils", "args": {"days": 7}, "id": "call_1"}], ["답"]]

    client.post(
        "/internal/chat",
        json={"memberId": 7, "question": "최근 7일 동안 뭐 썼어?"},
        headers={"X-Internal-Token": internal_token},
    )

    [(_, args)] = fake_til_posts.calls
    assert (args["since"], args["until"]) == (date(2025, 2, 23), date(2025, 3, 1))


def test_ends_with_error_event_when_search_fails(post_chat, spy_model, fake_store):
    fake_store.error = OperationalError("SELECT ...", {}, Exception("connection refused"))
    spy_model.replies = [[{"name": "search_my_tils", "args": {"query": "N+1"}, "id": "call_1"}]]

    res = post_chat({"memberId": 7, "question": QUESTION})

    assert read_events(res)[-1] == (
        "error",
        {"code": "AI_UNAVAILABLE", "message": "AI 서비스가 지금 응답할 수 없습니다."},
    )


def test_puts_earlier_questions_before_question_without_tutor_answers(post_chat, spy_model):
    history = [
        {"role": "user", "content": "내가 N+1 해결법을 뭐라고 정리했지?"},
        {"role": "assistant", "content": "Fetch Join을 정리했어요."},
    ]

    res = post_chat({"memberId": 7, "question": QUESTION, "history": history})

    assert res.status_code == 200
    sent = spy_model.received[0]
    assert [message.type for message in sent] == ["system", "human", "human"]
    assert "내가 N+1 해결법을 뭐라고 정리했지?" in sent[1].content
    assert "Fetch Join을 정리했어요." not in sent[1].content
    assert sent[2].content == QUESTION


def test_sends_ping_while_model_is_silent(post_chat, spy_model, monkeypatch):
    monkeypatch.setattr(fastapi.routing, "_PING_INTERVAL", 0.01)
    spy_model.delay = 0.05

    res = post_chat({"memberId": 7, "question": QUESTION})

    assert ": ping\n\n" in res.text
    assert [event for event, _ in read_events(res)] == ["progress", "delta", "done"]


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ({"memberId": 7, "question": "   "}, INVALID),
        ({"memberId": 7, "question": "가" * 501}, TOO_LONG),
        ({"memberId": 0, "question": QUESTION}, INVALID),
        ({"memberId": 2**63, "question": QUESTION}, INVALID),
        (
            {"memberId": 7, "question": QUESTION, "history": [{"role": "system", "content": "x"}]},
            INVALID,
        ),
    ],
    ids=["blank", "too-long", "zero-member-id", "member-id-over-bigint", "unknown-history-role"],
)
def test_rejects_bad_request_with_json_before_calling_model(post_chat, spy_model, body, expected):
    res = post_chat(body)

    assert res.status_code == 400
    assert res.headers["content-type"] == "application/json"
    assert res.json() == expected
    assert spy_model.received == []


@pytest.mark.parametrize(
    "headers",
    [{}, {"Content-Type": "text/plain"}],
    ids=["no-content-type", "text-plain"],
)
def test_rejects_body_that_is_not_declared_json(client, internal_token, spy_model, headers):
    res = client.post(
        "/internal/chat",
        content=json.dumps({"memberId": 7, "question": QUESTION}),
        headers={"X-Internal-Token": internal_token, **headers},
    )

    assert res.status_code == 400
    assert res.json() == INVALID
    assert spy_model.received == []


@pytest.mark.parametrize("question", [QUESTION, "가" * 501], ids=["valid", "too-long"])
def test_checks_token_before_question_and_model(client, spy_model, question):
    res = client.post("/internal/chat", json={"memberId": 7, "question": question})

    assert res.status_code == 401
    assert res.json() == UNAUTHORIZED
    assert spy_model.received == []


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (
            ModelRateLimitError("fake"),
            {
                "code": "AI_RATE_LIMITED",
                "message": "OpenAI 호출 한도를 넘었습니다. 잠시 뒤 다시 시도해 주세요.",
            },
        ),
        (
            RuntimeError("fake"),
            {"code": "AI_UNAVAILABLE", "message": "AI 서비스가 지금 응답할 수 없습니다."},
        ),
    ],
    ids=["rate-limited", "unexpected-error"],
)
def test_ends_with_error_event_when_model_fails_mid_stream(post_chat, spy_model, error, expected):
    spy_model.replies = [["앞부분"]]
    spy_model.error = error

    res = post_chat({"memberId": 7, "question": QUESTION})

    assert res.status_code == 200
    assert read_events(res) == [GENERATING, ("delta", {"text": "앞부분"}), ("error", expected)]
