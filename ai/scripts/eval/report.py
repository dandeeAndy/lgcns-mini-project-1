"""run_eval.py가 남긴 결과를 질문별 표나 설정별 합계로 보여 준다. OpenAI와 DB를 부르지 않는다.

판정은 결과 파일에 적힌 값이 아니라 지금 questions.py의 기준으로 다시 한다. 기준을 고쳐도
다시 묻지 않고 예전 결과를 같은 기준으로 비교할 수 있다.

    uv run python scripts/eval/report.py after                   # 질문별 표
    uv run python scripts/eval/report.py after --detail R2       # 한 질문의 반복별 Tool·출처·답
    uv run python scripts/eval/report.py before after --compare  # 설정별 합계 비교
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from questions import BY_ID, judge

RESULTS_DIR = Path(__file__).resolve().parent / "results"

SHORT_TOOL_NAMES = {
    "search_my_tils": "search",
    "my_recent_tils": "recent",
    "my_til_count_by_category": "count",
}

COMPARE_GROUPS: dict[str, set[str] | None] = {
    "평가 13개": {"R1", "R2", "R3", "R4", "T1", "T2", "T3", "T4", "B1", "B2", "O1", "O2", "O3"},
    "출처가 있는 질문": {
        "R1",
        "R2",
        "R3",
        "R4",
        "R5",
        "B1",
        "B2",
        "M1",
        "M2",
        "M3",
        "M4",
        "N1",
        "A1",
    },
    "섞인 질문": {"M1", "M2", "M3", "M4"},
    "전체": None,
}


def load(label: str) -> list[dict]:
    path = RESULTS_DIR / f"{label}.jsonl"
    if not path.exists():
        raise SystemExit(f"{path}가 없습니다. run_eval.py --label {label}로 먼저 만들어 주세요.")
    rows = [json.loads(line) for line in path.open(encoding="utf-8")]
    for row in rows:
        row.update(judge(BY_ID[row["id"]], row["calls"], row["sources"], row["answer"]))
    return rows


def call_text(call: dict) -> str:
    name = SHORT_TOOL_NAMES.get(call["name"], call["name"])
    args = ",".join(f"{key}={value}" for key, value in call["args"].items())
    return f"{name}({args})"


def table(label: str) -> None:
    by_id: dict[str, list[dict]] = defaultdict(list)
    for row in load(label):
        by_id[row["id"]].append(row)
    print(f"## {label}")
    print(
        "| ID | 구분 | 경로 | 출처 | 답 | 관련 없는 출처 | 빠진 출처 "
        "| 부른 Tool(첫 반복) | 모델 호출 |"
    )
    print("|---|---|---|---|---|---|---|---|---|")
    for qid, rows in by_id.items():
        n = len(rows)
        extra = ", ".join(sorted({title for row in rows for title in row["extra"]}))
        missing = ", ".join(sorted({title for row in rows for title in row["missing"]}))
        calls = ", ".join(call_text(call) for call in rows[0]["calls"]) or "-"
        model_calls = "/".join(str(row["model_calls"]) for row in rows)
        print(
            f"| {qid} | {rows[0]['group']} | {sum(r['route_ok'] for r in rows)}/{n} "
            f"| {sum(r['sources_ok'] for r in rows)}/{n} | {sum(r['answer_ok'] for r in rows)}/{n} "
            f"| {extra} | {missing} | {calls} | {model_calls} |"
        )


def detail(label: str, qid: str) -> None:
    rows = [row for row in load(label) if row["id"] == qid]
    if not rows:
        raise SystemExit(f"{label}에 {qid} 결과가 없습니다.")
    for row in rows:
        print(
            f"--- {qid} rep{row['rep']} 경로={row['route_ok']} 출처={row['sources_ok']} "
            f"답={row['answer_ok']} {row['elapsed']}초"
        )
        if row["error"]:
            print(f"  error {row['error']}")
        for call in row["calls"]:
            print(f"  call {call['name']} {call['args']}")
        for result in row["tool_results"]:
            print(f"  result {result['name']}: {result['content'][:300]!r}")
        print(f"  sources {row['sources']}")
        print(f"  answer {row['answer'][:500]!r}")


def summary(rows: list[dict], ids: set[str] | None) -> str:
    picked = [row for row in rows if ids is None or row["id"] in ids]
    n = len(picked)
    if not n:
        return "결과 없음"
    extra = sum(len(row["extra"]) for row in picked)
    missing = sum(len(row["missing"]) for row in picked)
    return (
        f"경로 {sum(r['route_ok'] for r in picked)}/{n} · "
        f"출처 정확 {sum(r['sources_ok'] for r in picked)}/{n} · "
        f"답 {sum(r['answer_ok'] for r in picked)}/{n} · "
        f"관련 없는 출처 {extra} · 빠진 출처 {missing} · "
        f"평균 {sum(r['elapsed'] for r in picked) / n:.1f}초"
    )


def compare(labels: list[str]) -> None:
    for label in labels:
        rows = load(label)
        print(f"## {label}")
        for name, ids in COMPARE_GROUPS.items():
            print(f"- {name}: {summary(rows, ids)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="평가 결과를 질문별 표나 설정별 합계로 보여 준다.")
    parser.add_argument("labels", nargs="+", help="results/<label>.jsonl의 label")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--compare", action="store_true", help="label마다 질문 묶음별 합계를 보여 준다"
    )
    mode.add_argument(
        "--detail", metavar="ID", help="첫 label에서 이 질문의 반복별 기록을 보여 준다"
    )
    args = parser.parse_args()
    if args.compare:
        compare(args.labels)
    elif args.detail:
        detail(args.labels[0], args.detail)
    else:
        for label in args.labels:
            table(label)


if __name__ == "__main__":
    main()
