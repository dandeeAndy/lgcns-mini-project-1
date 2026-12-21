# 튜터 평가 스크립트

이 폴더의 스크립트는 학습 튜터에게 정해 둔 질문을 실제 OpenAI로 묻고, 튜터가 맞게 답했는지 판정한다. 청크 크기·k·점수 기준을 바꾸거나 프롬프트·Tool을 고친 뒤, 바꾸기 전 코드(Before)와 바꾼 코드(After)를 같은 질문으로 재서 PR에 적을 때 쓴다(팀 `CLAUDE.md` 6.3절과 8절).

## 무엇을 재나

질문마다 세 가지를 판정한다.

| 판정 | 맞는 조건 |
| --- | --- |
| 경로 | 튜터가 질문에 맞는 Tool을 맞는 기간(`days`)으로 불렀다. 범위 밖 질문이면 Tool을 하나도 부르지 않았다 |
| 출처 | 답의 출처가 기대한 글과 정확히 같다. 관련 없는 글이 섞이거나 필요한 글이 빠지면 틀리다 |
| 답 | 답에 꼭 들어가야 할 말이 있고, 들어가면 안 되는 말(예: 근거가 있는데 "기록이 없다")이 없다 |

질문은 `questions.py`에 있다. 기본 실행은 26개를 묻는다.

| 묶음 | 질문 |
| --- | --- |
| 팀 평가 질문 13개 | RAG 4(R1~R4), Tool 4(T1~T4), 둘 다 2(B1·B2), 범위 밖 3(O1~O3) |
| 기록 없음·계정 분리 | N1, A1~A4 |
| 기간 계산 | T5("지난주") |
| 앞 대화 | H1(앞 대화의 튜터 답이 틀림), H2(앞 대화를 이어 받음) |
| 여러 글이 답인 RAG | R5 |
| 기록 조회와 검색을 함께 쓰는 질문 | M1~M4 |

T6·M5는 오늘을 목요일로 두고 "어제"를 묻는 질문이라 기본 실행에 들지 않는다. `--only T6,M5`로 이름을 대야 돈다.

## 오늘은 고정되어 있다

평가는 오늘을 2026-12-18(금)로 고정해서 묻는다(T6·M5만 2026-12-17 목). 평가용 글의 날짜가 이 날을 기준으로 놓여 있어서, 실제로 돌리는 날과 관계없이 "최근 7일", "이번 주", "어제"가 같은 글을 가리킨다.

## 질문을 받는 회원과 글

| 회원 | 글 | 글이 있는 곳 |
| --- | --- | --- |
| 시연 회원 A(900001)·B(900002) | `../sample_tils.json`의 8개 | 평가용 조각 표에만 넣는다. MariaDB에는 없다 |
| 기록 회원(기본 2) | `eval_tils.json`에서 `role`이 `tool`인 6개 | MariaDB(Spring으로 넣음)와 평가용 조각 표 |
| 다른 회원(기본 3) | `eval_tils.json`에서 `role`이 `other`인 1개 | MariaDB(Spring으로 넣음)와 평가용 조각 표 |

기록 조회 Tool(`my_recent_tils`, `my_til_count_by_category`)은 MariaDB를 읽으므로, 기록 회원과 다른 회원의 글은 Spring API로 MariaDB에 넣어야 한다. Spring이 회원 번호와 글 번호를 정하므로 PC마다 번호가 다를 수 있다. 그래서 회원 번호는 `--tool-member`·`--other-member` 옵션으로 받고, 출처는 글 번호가 아니라 글 제목으로 판정한다.

## 준비

1. DB를 띄운다. AI 서비스는 띄우지 않아도 된다. 평가 스크립트는 튜터 코드를 직접 부른다.

   ```bash
   docker compose up -d mariadb pgvector
   ```

2. 저장소 루트 `.env`에 아래 값이 있어야 한다. 값은 팀 메신저로 받는다.
   - `OPENAI_API_KEY`
   - `VECTOR_DB_*`(PGvector 접속)
   - `TIL_DB_READONLY_USERNAME`·`TIL_DB_READONLY_PASSWORD`(MariaDB 읽기 전용 계정). 이 계정에 `til_db`의 SELECT 권한이 있어야 한다.

3. 기록 회원과 다른 회원의 글을 MariaDB에 넣는다(아래 절).

### 기록 회원과 다른 회원의 글 넣기

글은 Spring의 TIL API로 넣는다. 요청과 응답 모양은 `docs/api.md`의 "인증과 업무" 절과 "TIL 글" 절을 따른다. Postman이나 TIL 작성 화면으로 넣으면 된다.

1. Spring을 띄운다(`cd backend && ./mvnw spring-boot:run`). AI 서비스가 꺼져 있으면 Spring의 색인 요청은 실패하지만 글은 저장된다. 평가용 조각 표는 아래 `build_tables.py`가 따로 채운다.
2. 회원 두 명을 만든다. `POST /api/auth/signup`에 `username`, `email`, `nickname`, `password`를 보낸다. 한 명은 기록 회원, 한 명은 다른 회원이다.
3. 회원마다 `POST /api/auth/login`으로 로그인해 `accessToken`을 받고, 그 토큰으로 `GET /api/members/me`를 불러 `id`(회원 번호)를 적어 둔다. 이 번호를 `--tool-member`·`--other-member`에 쓴다.
4. `GET /api/categories`로 과목 이름(`name`)마다 `id`를 확인한다.
5. `eval_tils.json`의 글을 `POST /api/tils`로 넣는다. `role`이 `tool`인 6개는 기록 회원의 토큰으로, `other`인 1개는 다른 회원의 토큰으로 보낸다. 본문은 `{"title", "content", "categoryId", "studyDate"}`이고, `categoryId`는 4번에서 확인한 과목 번호다. 제목·본문·과목·날짜는 파일과 글자 하나까지 같게 넣는다.

기록 회원에게는 이 6개 말고 다른 글이 없어야 한다. "이번 주 몇 개", "가장 많이 기록한 과목" 같은 질문의 정답이 글 개수에 기대기 때문이다. `build_tables.py`는 MariaDB의 글이 `eval_tils.json`과 다르면 다른 점을 경고로 보여 준다.

## 돌리는 순서

명령은 모두 `ai/`에서 돌린다. OpenAI나 DB를 부르는 명령에는 `--env-file ../.env`를 붙인다. 튜터 설정은 원래 저장소 루트의 `.env`를 스스로 읽지만, 아래 "develop과 비교"처럼 다른 폴더의 코드를 쓸 때는 그 폴더에 `.env`가 없으므로 이 옵션으로 같은 값을 넘긴다.

```bash
cd ai

# 1. 청크 크기별 평가용 조각 표를 만들고 글을 색인한다(임베딩만 부름)
uv run --env-file ../.env python scripts/eval/build_tables.py 600 --tool-member 2 --other-member 3

# 2. 질문을 묻는다(실제 OpenAI). 결과는 scripts/eval/results/<label>.jsonl
uv run --env-file ../.env python scripts/eval/run_eval.py --label after --tool-member 2 --other-member 3

# 3. 결과를 본다(OpenAI·DB를 부르지 않음)
uv run python scripts/eval/report.py after                    # 질문별 표
uv run python scripts/eval/report.py after --detail R2        # 한 질문의 반복별 Tool·출처·답
uv run python scripts/eval/report.py before after --compare   # 결과 파일별 합계 비교
```

- 평가용 조각 표 이름은 `til_chunk_eval_c<청크 크기>`다. 서비스가 쓰는 조각 표(`til_chunk`)는 건드리지 않는다. `build_tables.py`는 다시 돌려도 같은 표가 되고, 이번에 색인하지 않은 글의 조각은 지운다.
- `run_eval.py`는 `--chunk`·`--k`·`--th`를 주지 않으면 실행하는 코드의 기본값을 쓴다. 쓰는 값과 튜터 코드 위치를 처음에 출력한다. 청크 크기를 바꿔 물으려면 그 크기의 표를 먼저 만든다.
- 회원 번호 옵션은 `build_tables.py`와 `run_eval.py`에 같은 값을 준다. 기본값은 2와 3이다.

`run_eval.py`의 다른 옵션은 아래와 같다.

| 옵션 | 하는 일 |
| --- | --- |
| `--repeats N` | 질문마다 N번 묻는다(기본 3). 모델 답이 매번 달라서 여러 번 묻는다 |
| `--only R1,T1` | 이 질문만 묻는다 |
| `--concurrency N` | N개를 동시에 묻는다(기본 4) |
| `--append` | 결과 파일을 덮어쓰지 않고 뒤에 붙인다 |
| `--retry-errors` | 결과 파일에서 오류(예: OpenAI 시간 초과)가 난 줄만 다시 묻고 그 자리를 바꾼다 |

`report.py`는 결과 파일에 적힌 판정이 아니라 지금 `questions.py`의 기준으로 다시 판정한다. 판정 기준을 고쳐도 다시 묻지 않고 예전 결과를 같은 기준으로 비교할 수 있다.

응답 시간은 동시에 묻는 수와 다른 실행에 따라 달라진다. 시간을 비교하려면 같은 `--concurrency`로, 다른 실행이 없을 때 잰다.

## develop과 비교하기 (Before/After)

develop 코드를 다른 폴더에 꺼내고, `PYTHONPATH`로 그 폴더의 `til_ai`를 먼저 읽게 해서 같은 평가 스크립트로 묻는다. 두 코드의 의존성(`ai/uv.lock`)이 같을 때만 이렇게 돌린다.

```bash
# 저장소 루트에서: develop 코드를 옆 폴더에 꺼낸다
git fetch origin
git worktree add --detach ../til-develop origin/develop

# ai/에서: develop 코드로 묻는다
cd ai
PYTHONPATH="$(cd ../../til-develop/ai/src && pwd)" \
  uv run --env-file ../.env python scripts/eval/run_eval.py --label before_develop

# 지금 코드로 묻고 비교한다
uv run --env-file ../.env python scripts/eval/run_eval.py --label after
uv run python scripts/eval/report.py before_develop after --compare

# 다 쓰면 꺼낸 폴더를 지운다(저장소 루트에서)
git worktree remove ../til-develop
```

- 처음 출력되는 "튜터 코드" 줄이 꺼낸 폴더를 가리키는지 확인한다.
- `--th` 등을 주지 않으면 develop 코드의 기본값으로 잰다. 같은 점수 기준으로 비교하려면 두 실행에 같은 값을 준다.
- 평가용 조각 표는 두 코드가 함께 쓴다. 글을 쪼개는 방식(`retrieval/chunking.py`)이 두 코드에서 다르면 표를 코드마다 다시 만든다.

## 검색만 재기 (sweep)

`sweep.py`는 채팅 모델을 부르지 않고 검색만 재서 청크 크기·k·점수 기준을 비교한다. 검색어는 평가 질문에서 모델이 실제로 쓴 검색어와 그 변형이고, 검색어마다 꼭 찾아야 하는 글과 찾아도 괜찮은 글을 정해 두었다.

```bash
# 재려는 청크 크기의 표를 먼저 만든다
uv run --env-file ../.env python scripts/eval/build_tables.py 300 400 600 800 1000

uv run --env-file ../.env python scripts/eval/sweep.py collect --sizes 300 400 600 800 1000  # 점수 모으기(임베딩만)
uv run python scripts/eval/sweep.py score      # 청크·k·점수 기준 조합별 표
uv run python scripts/eval/sweep.py show 600   # 청크 600에서 검색어별 위 5개 글과 점수
```

## 비용

`run_eval.py`는 실제 OpenAI(`gpt-4o-mini`)를 부른다. 기본 실행 한 번은 26개 질문 × 3번 = 78번 묻고, 질문 한 번에 모델을 1~4번 부른다. 2026-12-20 결과에서 질문 한 번의 입력 토큰은 평균 3,157개(develop)와 4,504개(`feature/ai-quality-tuning`)였다. `build_tables.py`와 `sweep.py collect`는 임베딩(`text-embedding-3-small`)만 부른다. 먼저 `--only`와 `--repeats 1`로 몇 개만 돌려 보고 전체를 돌린다.

## LangSmith

루트 `.env`에서 LangSmith 추적을 켜 두었다면 평가 실행도 기록된다. 평가 실행에는 `eval-stage6` 태그와 `--label` 값이 태그로 붙고, 메타데이터에 질문 ID(`eval_id`)와 반복 번호(`rep`)가 들어간다.

## 정리

```bash
uv run --env-file ../.env python scripts/eval/build_tables.py --drop 300 400 600 800 1000   # 평가용 조각 표 지우기
```

결과 파일(`scripts/eval/results/`)은 git에 올라가지 않는다. MariaDB에 넣은 평가용 글은 필요 없으면 `DELETE /api/tils/{id}`로 지운다.

## 파일

| 파일 | 하는 일 |
| --- | --- |
| `questions.py` | 질문, 기대하는 경로·출처·답, 판정 함수 |
| `common.py` | 평가용 설정, 회원 옵션, 조각 표 확인, 튜터 그래프 만들기 |
| `build_tables.py` | 평가용 조각 표 만들기·지우기 |
| `run_eval.py` | 질문을 묻고 결과를 JSONL로 남기기 |
| `report.py` | 결과를 표와 합계로 보기 |
| `sweep.py` | 검색만 재서 설정 비교하기 |
| `eval_tils.json` | 기록 회원과 다른 회원의 글 |
| `RESULTS-2026-12-20.md` | 2026-12-20에 잰 develop과 `feature/ai-quality-tuning`의 비교 |
