import httpx
import openai
import pytest
from langchain_core.embeddings import Embeddings

from til_ai.errors import UNAVAILABLE_MESSAGE, ErrorCode, ServiceError

INVALID = {"code": "VALIDATION_FAILED", "message": "요청 값을 확인해 주세요."}
UNAVAILABLE = {"code": "AI_UNAVAILABLE", "message": "AI 서비스가 지금 응답할 수 없습니다."}
RATE_LIMITED = {
    "code": "AI_RATE_LIMITED",
    "message": "OpenAI 호출 한도를 넘었습니다. 잠시 뒤 다시 시도해 주세요.",
}

BODY = {
    "postId": 42,
    "memberId": 7,
    "title": "JPA 연관관계와 N+1",
    "category": "DB",
    "studyDate": "2026-12-03",
    "content": "## 문제\nN+1이 났다.",
}


class RateLimitedEmbeddings(Embeddings):
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError

    def embed_query(self, text: str) -> list[float]:
        raise NotImplementedError

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        response = httpx.Response(429, request=httpx.Request("POST", "https://api.openai.com"))
        raise openai.RateLimitError(
            "limit", response=response, body={"code": "rate_limit_exceeded"}
        )


@pytest.fixture
def headers(internal_token):
    return {"X-Internal-Token": internal_token}


def test_index_returns_204_and_replaces_chunks(client, headers, fake_table):
    res = client.post("/internal/index", json=BODY, headers=headers)

    assert res.status_code == 204
    assert res.content == b""
    [(content, _, metadata)] = fake_table.rows
    assert content.startswith("[JPA 연관관계와 N+1 / 2026-12-03]\n")
    assert (metadata["member_id"], metadata["post_id"]) == (7, 42)


def test_index_rejects_bad_body_without_touching_table(client, headers, fake_table):
    res = client.post("/internal/index", json={**BODY, "postId": 0}, headers=headers)

    assert res.status_code == 400
    assert res.json() == INVALID
    assert fake_table.calls == []


def test_index_returns_503_when_pgvector_fails(client, headers, fake_table):
    fake_table.error = ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE)

    res = client.post("/internal/index", json=BODY, headers=headers)

    assert res.status_code == 503
    assert res.json() == UNAVAILABLE


def test_index_returns_429_when_openai_is_rate_limited(client, headers, fake_table):
    fake_table.embeddings = RateLimitedEmbeddings()

    res = client.post("/internal/index", json=BODY, headers=headers)

    assert res.status_code == 429
    assert res.json() == RATE_LIMITED
    assert fake_table.calls == []


def test_delete_returns_204_for_existing_and_missing_post(client, headers, fake_table):
    client.post("/internal/index", json=BODY, headers=headers)

    first = client.delete("/internal/index/42", headers=headers)
    again = client.delete("/internal/index/42", headers=headers)

    assert (first.status_code, again.status_code) == (204, 204)
    assert fake_table.rows == []


@pytest.mark.parametrize("post_id", ["0", "-1", "abc", str(2**63)])
def test_delete_rejects_bad_post_id(client, headers, fake_table, post_id):
    res = client.delete(f"/internal/index/{post_id}", headers=headers)

    assert res.status_code == 400
    assert res.json() == INVALID
    assert fake_table.calls == []
