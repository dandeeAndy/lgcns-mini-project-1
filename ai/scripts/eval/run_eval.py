"""평가 질문을 실제 OpenAI로 튜터에게 묻고, 부른 Tool·인자·출처·답·토큰을 JSONL로 남긴다.

튜터는 서비스와 같은 `run()`과 그래프로 돌리고, 조각 표만 평가용 표로 바꾼다.
결과는 `results/<label>.jsonl`에 질문 한 번마다 한 줄로 쓴다.
`--chunk`·`--k`·`--th`를 주지 않으면 실행하는 코드의 기본값을 쓰므로, develop 코드로 돌리면
develop의 기본값으로 잰다.

    uv run --env-file ../.env python scripts/eval/run_eval.py --label after
    uv run --env-file ../.env python scripts/eval/run_eval.py --label after_th035 --th 0.35
    uv run --env-file ../.env python scripts/eval/run_eval.py --label thu --only T6,M5 --repeats 6
    uv run --env-file ../.env python scripts/eval/run_eval.py --label after --retry-errors
"""

import argparse
import asyncio
import json
import time
from pathlib import Path

from common import (
    RESULTS_DIR,
    Env,
    add_member_options,
    describe,
    eval_settings,
    members_from,
    open_env,
    table_ready,
)
from langchain_core.messages import AIMessage, ToolMessage
from questions import BY_ID, NOW, QUESTIONS, Members, Q, judge

import til_ai
from til_ai.agents.tutor.agent import run
from til_ai.agents.tutor.schemas import ChatRequest, ChatTurn, Done, Progress
from til_ai.errors import ServiceError

TRACE_TAG = "eval-stage6"


class Recorder:
    """튜터 그래프를 감싸 마지막 상태(메시지 전체)를 남기고, 실행 기록에 평가 태그를 붙인다.

    `run()`이 돌려주는 이벤트에는 Tool 인자와 토큰 수가 없어서 그래프 상태에서 읽는다.
    """

    def __init__(self, graph, tags: list[str], metadata: dict) -> None:
        self.graph = graph
        self.tags = tags
        self.metadata = metadata
        self.final: dict = {}

    def astream(self, input, *, config, context, stream_mode):
        config = {**config, "tags": self.tags, "metadata": self.metadata}

        async def stream():
            async for mode, payload in self.graph.astream(
                input, config=config, context=context, stream_mode=stream_mode
            ):
                if mode == "values":
                    self.final = payload
                yield mode, payload

        return stream()


async def ask(
    env: Env, q: Q, members: Members, label: str, rep: int, sem: asyncio.Semaphore
) -> dict:
    async with sem:
        member_id = members.id_of(q.member)
        recorder = Recorder(env.graph, [TRACE_TAG, label], {"eval_id": q.id, "rep": rep})
        started = time.monotonic()
        answer, sources, steps, error = "", [], [], None
        try:
            stream = run(
                ChatRequest(
                    member_id=member_id,
                    question=q.text,
                    history=[ChatTurn(role=role, content=content) for role, content in q.history],
                ),
                graph=recorder,
                settings=env.settings,
                now=q.now or NOW,
            )
            async for event in stream:
                if isinstance(event, Progress):
                    steps.append(event.step)
                elif isinstance(event, Done):
                    answer = event.answer
                    sources = event.sources
        except ServiceError as exc:
            error = f"{exc.code}: {exc}"
        elapsed = time.monotonic() - started

        messages = recorder.final.get("messages", [])
        calls, results = [], []
        model_calls = 0
        tokens = {"input": 0, "output": 0, "missing": 0}
        for message in messages:
            # 앞 대화로 넣은 메시지에는 response_metadata가 없다. 이번에 모델이 만든 메시지만 센다.
            if isinstance(message, AIMessage) and message.response_metadata:
                model_calls += 1
                if usage := message.usage_metadata:
                    tokens["input"] += usage["input_tokens"]
                    tokens["output"] += usage["output_tokens"]
                else:
                    tokens["missing"] += 1
            if isinstance(message, AIMessage):
                calls += [
                    {"name": call["name"], "args": call["args"]} for call in message.tool_calls
                ]
            elif isinstance(message, ToolMessage):
                results.append({"name": message.name, "content": str(message.content)[:600]})
        source_titles = [source.title for source in sources]
        row = {
            "label": label,
            "id": q.id,
            "group": q.group,
            "rep": rep,
            "member": member_id,
            "question": q.text,
            "settings": {
                "chunk": env.settings.chunk_size,
                "k": env.settings.retrieval_k,
                "th": env.settings.retrieval_score_threshold,
            },
            "calls": calls,
            "tool_results": results,
            "model_calls": model_calls,
            "sources": source_titles,
            "source_ids": [source.post_id for source in sources],
            "answer": answer,
            "error": error,
            "elapsed": round(elapsed, 2),
            "steps": steps,
            "tokens": tokens,
        }
        row.update(judge(q, calls, source_titles, answer))
        return row


def write_rows(path: Path, rows: list[dict], mode: str) -> None:
    with path.open(mode, encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")


def pick_questions(parser: argparse.ArgumentParser, only: str) -> list[Q]:
    if not only:
        return QUESTIONS
    ids = [qid.strip() for qid in only.split(",") if qid.strip()]
    if unknown := [qid for qid in ids if qid not in BY_ID]:
        parser.error(f"없는 질문 ID입니다: {', '.join(unknown)}")
    return [BY_ID[qid] for qid in ids]


async def main() -> int:
    parser = argparse.ArgumentParser(description="평가 질문을 튜터에게 묻고 결과를 JSONL로 남긴다.")
    parser.add_argument("--label", required=True, help="결과 파일 이름(results/<label>.jsonl)")
    parser.add_argument("--chunk", type=int, help="청크 크기. 주지 않으면 코드 기본값")
    parser.add_argument("--k", type=int, help="검색 조각 수 k. 주지 않으면 코드 기본값")
    parser.add_argument("--th", type=float, help="검색 점수 기준. 주지 않으면 코드 기본값")
    parser.add_argument("--repeats", type=int, default=3, help="질문마다 묻는 횟수 (기본 3)")
    parser.add_argument(
        "--only",
        default="",
        help="쉼표로 나눈 질문 ID만 묻는다(예: R1,T1). 목요일 질문 T6·M5는 이 옵션으로만 돈다",
    )
    parser.add_argument("--concurrency", type=int, default=4, help="동시에 묻는 질문 수 (기본 4)")
    parser.add_argument(
        "--append", action="store_true", help="결과 파일을 덮어쓰지 않고 뒤에 붙인다"
    )
    parser.add_argument(
        "--retry-errors",
        action="store_true",
        help="결과 파일에서 오류가 난 줄만 다시 묻고 그 자리를 바꾼다",
    )
    add_member_options(parser)
    args = parser.parse_args()
    members = members_from(parser, args)
    path = RESULTS_DIR / f"{args.label}.jsonl"

    if args.retry_errors:
        if not path.exists():
            parser.error(f"{path}가 없습니다.")
        rows = [json.loads(line) for line in path.open(encoding="utf-8")]
        todo = [(i, row) for i, row in enumerate(rows) if row["error"]]
        if not todo:
            print(f"{args.label}: 다시 물을 오류가 없습니다.")
            return 0
        jobs = [(BY_ID[row["id"]], row["rep"]) for _, row in todo]
    else:
        questions = pick_questions(parser, args.only)
        jobs = [(q, rep) for rep in range(args.repeats) for q in questions]

    settings = eval_settings(chunk_size=args.chunk, k=args.k, threshold=args.th)
    print(f"튜터 코드: {Path(til_ai.__file__).parent}")
    print(f"설정: {describe(settings)}")
    if not await table_ready(settings, (q.member for q, _ in jobs), members):
        return 1

    sem = asyncio.Semaphore(args.concurrency)
    async with open_env(settings) as env:
        answered = await asyncio.gather(
            *(ask(env, q, members, args.label, rep, sem) for q, rep in jobs)
        )

    RESULTS_DIR.mkdir(exist_ok=True)
    if args.retry_errors:
        for (i, _), row in zip(todo, answered, strict=True):
            rows[i] = row
        write_rows(path, rows, "w")
    else:
        rows = answered
        write_rows(path, rows, "a" if args.append else "w")

    n = len(rows)
    route = sum(row["route_ok"] for row in rows)
    sources = sum(row["sources_ok"] for row in rows)
    answers = sum(row["answer_ok"] for row in rows)
    errors = sum(bool(row["error"]) for row in rows)
    seconds = sum(row["elapsed"] for row in rows) / n
    print(
        f"{args.label}: {n}번, 경로 {route}/{n}, 출처 {sources}/{n}, 답 {answers}/{n}, "
        f"오류 {errors}, 평균 {seconds:.1f}초"
    )
    print(f"결과: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
