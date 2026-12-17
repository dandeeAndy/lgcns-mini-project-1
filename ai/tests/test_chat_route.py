import json

import fastapi.routing
import httpx
import pytest
from langchain_core.exceptions import ModelRateLimitError

from til_ai.agents.tutor import agent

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
    spy_model.pieces = ["N+1은 ", "문제입니다."]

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
    assert spy_model.received == [agent.build_messages(QUESTION)]


def test_sends_ping_while_model_is_silent(post_chat, spy_model, monkeypatch):
    monkeypatch.setattr(fastapi.routing, "_PING_INTERVAL", 0.01)
    spy_model.delay = 0.05

    res = post_chat({"memberId": 7, "question": QUESTION})

    assert ": ping\n\n" in res.text
    assert [event for event, _ in read_events(res)] == ["progress", "delta", "done"]


@pytest.mark.parametrize(
    ("question", "expected"),
    [("   ", INVALID), ("가" * 501, TOO_LONG)],
    ids=["blank", "too-long"],
)
def test_rejects_bad_question_with_json_before_calling_model(
    post_chat, spy_model, question, expected
):
    res = post_chat({"memberId": 7, "question": question})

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
    spy_model.pieces = ["앞부분"]
    spy_model.error = error

    res = post_chat({"memberId": 7, "question": QUESTION})

    assert res.status_code == 200
    assert read_events(res) == [GENERATING, ("delta", {"text": "앞부분"}), ("error", expected)]
