"""LLM 없이 검색만 재서 청크 크기·k·점수 기준을 비교한다.

- `collect`: 청크 크기마다 검색어를 임베딩해 평가용 조각 표에서 위 10개 조각과 점수를 모은다.
  임베딩만 부르고 채팅 모델은 부르지 않는다. 표는 build_tables.py로 먼저 만든다.
- `score`: 모은 점수로 k·점수 기준·상대 기준 조합마다 표를 만든다. 아무것도 부르지 않는다.
- `show`: 한 청크 크기에서 검색어마다 위 5개 글과 점수를 보여 준다.

검색어는 평가 질문에서 모델이 실제로 쓴 검색어와 그 변형이다. `must`는 꼭 찾아야 하는 글,
`ok`는 찾아도 괜찮은 글(`must` 포함)이고, `must`가 비면 "기록 없음"이 정답이다.

    uv run --env-file ../.env python scripts/eval/sweep.py collect --sizes 300 400 600 800 1000
    uv run python scripts/eval/sweep.py score
    uv run python scripts/eval/sweep.py show 600
"""

import argparse
import asyncio
import json

from common import (
    RESULTS_DIR,
    add_member_options,
    eval_settings,
    members_from,
    open_env,
    table_ready,
)
from questions import (
    COSINE,
    COUNTING,
    ENTITY_GRAPH,
    FETCH_JOIN,
    GROUPING,
    INDEX,
    LAZY,
    MAPPING,
    N_PLUS_ONE,
    OTHER,
    OTHER_MEMO,
    PROMPT_FILE,
    PROPAGATION,
    READ_ONLY,
    RECORD,
    SAMPLE_A,
    SAMPLE_B,
    TOOL,
    USE_EFFECT,
    Members,
)

from til_ai.retrieval.embeddings import embed_query

SCORES_FILE = RESULTS_DIR / "sweep_scores.json"
SIZES = (300, 400, 600, 800, 1000)
SEARCH_K = 10

# (회원 역할, 검색어, must, ok)
QUERIES: list[tuple[str, str, set[str], set[str]]] = [
    (SAMPLE_A, "N+1 문제", {N_PLUS_ONE}, {N_PLUS_ONE}),
    (SAMPLE_A, "N+1 문제 해결", {N_PLUS_ONE}, {N_PLUS_ONE}),
    (SAMPLE_A, "readOnly", {READ_ONLY}, {READ_ONLY}),
    (SAMPLE_A, "트랜잭션 readOnly", {READ_ONLY}, {READ_ONLY}),
    (SAMPLE_A, "useEffect 의존성 배열 빈 배열", {USE_EFFECT}, {USE_EFFECT}),
    (SAMPLE_A, "Java record 불변 객체", {RECORD}, {RECORD}),
    (SAMPLE_A, "record 불변", {RECORD}, {RECORD}),
    (SAMPLE_A, "프롬프트 파일 분리", {PROMPT_FILE}, {PROMPT_FILE}),
    (SAMPLE_A, "JPA", {N_PLUS_ONE}, {N_PLUS_ONE}),
    (SAMPLE_A, "Kubernetes 파드", set(), set()),
    (SAMPLE_A, "Kubernetes", set(), set()),
    (SAMPLE_A, "Docker 볼륨", set(), set()),
    (SAMPLE_A, "Redis 캐시", set(), set()),
    (SAMPLE_B, "readOnly", set(), set()),
    (SAMPLE_B, "트랜잭션 readOnly", set(), set()),
    (SAMPLE_B, "N+1 문제", {ENTITY_GRAPH}, {ENTITY_GRAPH}),
    (SAMPLE_B, "스트림 개수 세기", {COUNTING}, {COUNTING}),
    (SAMPLE_B, "코사인 유사도", {COSINE}, {COSINE}),
    (TOOL, "JPA", {FETCH_JOIN, LAZY, MAPPING}, {FETCH_JOIN, LAZY, MAPPING}),
    (TOOL, "fetch join", {FETCH_JOIN}, {FETCH_JOIN, LAZY}),
    (TOOL, "지연 로딩", {LAZY}, {FETCH_JOIN, LAZY, MAPPING}),
    (TOOL, "연관관계 매핑", {MAPPING}, {FETCH_JOIN, LAZY, MAPPING}),
    (TOOL, "트랜잭션", {PROPAGATION}, {PROPAGATION}),
    (TOOL, "트랜잭션 전파", {PROPAGATION}, {PROPAGATION}),
    (TOOL, "인덱스", {INDEX}, {INDEX}),
    (TOOL, "인덱스 실행 계획", {INDEX}, {INDEX}),
    (TOOL, "N+1", {FETCH_JOIN}, {FETCH_JOIN, LAZY}),
    (TOOL, "groupingBy", {GROUPING}, {GROUPING}),
    (TOOL, "Kubernetes", set(), set()),
    (TOOL, "React", set(), set()),
    (OTHER, "JPA", {OTHER_MEMO}, {OTHER_MEMO}),
    (OTHER, "트랜잭션 전파", set(), set()),
]


async def collect(sizes: list[int], members: Members) -> int:
    data: dict[str, list[dict]] = {}
    vectors: dict[str, list[float]] = {}
    roles = [role for role, *_ in QUERIES]
    for size in sizes:
        settings = eval_settings(chunk_size=size)
        if not await table_ready(settings, roles, members):
            return 1
        async with open_env(settings) as env:
            rows = []
            for role, query, must, ok in QUERIES:
                if query not in vectors:
                    vectors[query] = await embed_query(env.embeddings, query)
                found = await env.table.search(
                    vectors[query], member_id=members.id_of(role), k=SEARCH_K
                )
                rows.append(
                    {
                        "role": role,
                        "member": members.id_of(role),
                        "query": query,
                        "must": sorted(must),
                        "ok": sorted(ok),
                        "found": [[doc.metadata["title"], round(score, 4)] for doc, score in found],
                    }
                )
            data[str(size)] = rows
    RESULTS_DIR.mkdir(exist_ok=True)
    SCORES_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"모음: {SCORES_FILE}")
    return 0


def pick(found: list, k: int, threshold: float, delta: float | None) -> set[str]:
    """위 k개 가운데 점수 기준을 넘는 글 제목. `delta`가 있으면 1등 점수 − delta도 넘어야 한다."""
    top = found[:k]
    if not top:
        return set()
    floor = threshold if delta is None else max(threshold, top[0][1] - delta)
    return {title for title, score in top if score >= floor}


def evaluate(rows: list[dict], k: int, threshold: float, delta: float | None) -> dict:
    must_total = must_hit = noise = false_hits = no_record = 0
    for row in rows:
        got = pick(row["found"], k, threshold, delta)
        must, ok = set(row["must"]), set(row["ok"])
        must_total += len(must)
        must_hit += len(must & got)
        noise += len(got - ok)
        if not must:
            no_record += 1
            false_hits += bool(got)
    return {
        "recall": f"{must_hit}/{must_total}",
        "noise": noise,
        "false_hits": f"{false_hits}/{no_record}",
    }


def load_scores() -> dict[str, list[dict]]:
    if not SCORES_FILE.exists():
        raise SystemExit(f"{SCORES_FILE}가 없습니다. sweep.py collect를 먼저 돌려 주세요.")
    return json.loads(SCORES_FILE.read_text(encoding="utf-8"))


def score() -> None:
    data = load_scores()
    print(
        "| 청크 | k | 점수 기준 | 상대 기준 | 찾은 정답 글 | 관련 없는 글 "
        "| 기록 없음인데 나온 검색 |"
    )
    print("|---|---|---|---|---|---|---|")
    for size in sorted(data, key=int):
        for k in (3, 4, 6):
            for threshold in (0.25, 0.3, 0.33, 0.35, 0.4):
                for delta in (None, 0.1):
                    result = evaluate(data[size], k, threshold, delta)
                    relative = "-" if delta is None else f"1등-{delta}"
                    print(
                        f"| {size} | {k} | {threshold} | {relative} | {result['recall']} "
                        f"| {result['noise']} | {result['false_hits']} |"
                    )


def show(size: int) -> None:
    """★는 꼭 찾아야 하는 글, ○는 찾아도 괜찮은 글, ✗는 관련 없는 글이다."""
    data = load_scores()
    if str(size) not in data:
        raise SystemExit(f"청크 {size}의 점수가 없습니다. collect --sizes {size}로 모아 주세요.")
    for row in data[str(size)]:
        marks = []
        for title, value in row["found"][:5]:
            mark = "★" if title in row["must"] else ("○" if title in row["ok"] else "✗")
            marks.append(f"{mark}{title}:{value:.3f}")
        print(f"{row['member']:>6} {row['query']:<24} {' / '.join(marks)}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="LLM 없이 검색만 재서 청크·k·점수 기준을 비교한다."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    collect_parser = commands.add_parser("collect", help="검색 점수를 모은다(임베딩만 부름)")
    collect_parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=list(SIZES),
        help="청크 크기들 (기본 300 400 600 800 1000)",
    )
    add_member_options(collect_parser)
    commands.add_parser("score", help="모은 점수로 설정 조합별 표를 만든다")
    show_parser = commands.add_parser("show", help="한 청크 크기의 검색어별 위 5개를 보여 준다")
    show_parser.add_argument("size", type=int, help="청크 크기")
    args = parser.parse_args()
    if args.command == "collect":
        return asyncio.run(collect(args.sizes, members_from(collect_parser, args)))
    if args.command == "score":
        score()
    else:
        show(args.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
