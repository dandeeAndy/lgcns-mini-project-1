# AGENTS.md – TIL 학습 도우미

<!-- BEGIN:nextjs-agent-rules -->
## This is NOT the Next.js you know

This version has breaking changes. APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `frontend/node_modules/next/dist/docs/` before writing any frontend code, and heed deprecation notices.

This block is written and re-added by `next dev` (see `node_modules/next/dist/server/lib/generate-agent-files.js`). Commit it with your work so the tree stays clean.
<!-- END:nextjs-agent-rules -->

이 저장소에서 코드를 쓰는 사람과 AI 에이전트는 아래 규칙을 따른다. 기준 문서는 팀 작업 지도(TIL 학습 도우미 2일 완성 작업 지도)와 `inspirecamp7/Project_Guide`의 `1-1프로젝트_가이드.md`다. 단, AI 파트는 가이드와 달리 Python 서비스 `ai/`로 나누며, AI 구조는 이 파일과 `docs/design.md`·`docs/api.md`를 따른다. 이 파일과 작업 지도에 없는 기능은 만들지 않는다.

## 1. 프로젝트 한 줄 요약

내가 쓴 TIL을 게시판에 올리면, 챗봇이 **내 글만** 근거로 학습 내용을 다시 설명해 준다. 글을 저장·수정·삭제하면 벡터 색인도 같이 바뀐다.

- 최소 완성선 (2일차 점심): 로그인 → 내 TIL 목록 → RAG "내가 정리한 N+1 해결법" → Tool "이번 주 쓴 TIL"
- 2일차 끝에 기능을 동결한다. 그 뒤에는 버그 수정, 문서, 튜닝, 발표 준비만 한다.

## 2. 기술 스택 (바꾸지 않는다)

| 영역 | 기술 |
| --- | --- |
| Backend | Spring Boot 4.0.10, Java 17, Maven, Spring Security + JWT (BCrypt), Spring Data JPA |
| AI | Python 3.12 + FastAPI 서비스(`ai/`, :8000). `langchain-openai`(ChatOpenAI), `langchain`(`create_agent`, Tool 반복은 LangGraph가 돌림), `langchain-postgres`(PGVectorStore), `langchain-text-splitters`, Tool은 `@tool` |
| LLM · 임베딩 | OpenAI `gpt-4o-mini`, `text-embedding-3-small` (1536차원) |
| DB | MariaDB :3306 (Spring JPA가 쓰고, AI 서비스는 읽기 전용 계정으로 조회), PGvector :5432 (AI 서비스만 씀) |
| Frontend | Next.js (App Router), `react-markdown` |
| 실행 | Docker Compose (MariaDB · PGvector · AI 서비스) |

- 웹 검색 등 외부 실시간 데이터는 쓰지 않는다.
- Spring Boot는 MariaDB DataSource 하나만 쓴다. PGvector 연결과 Spring AI 의존성은 Spring에 두지 않는다(AI 서비스가 맡는다).

## 3. 담당과 파일 소유권

각자 맡은 파일만 고친다. 다른 사람 영역은 PR이나 메시지로 요청한다.

| 담당 | 맡는 일 | 주로 고치는 곳 |
| --- | --- | --- |
| BE1 (공통 기반) | 프로젝트 생성, `DataSourceConfig`, 회원가입·로그인 JWT, CORS, 공통 오류 응답, Category, ChatMessage, `/api/members/me`, `/api/categories`, `/api/chat/messages`, `POST /api/chat`(AI 서비스로 중계), AI 클라이언트(질문·색인·색인 삭제 호출) | `config/`, `security/`, `exception/`, `member/`, `category/`, `chat/`, `aiclient/`, `pom.xml`, `application.properties`, `docker-compose.yml` |
| BE2 (TIL 글) | TilPost 엔티티, 작성·수정·삭제·상세·목록 API, 소유자 검증, 저장·수정·삭제 뒤 AI 클라이언트로 색인 요청, `indexed_at` 관리와 기동 시 재색인 | `til/` (엔티티, Repository, Service, Controller, DTO) |
| AI | Python AI 서비스: 내부 API(질문, 색인, 색인 삭제), RAG, `@tool` 3개(`search_my_tils(query, days)`: 내 TIL 내용 검색(`days`는 선택), `my_recent_tils(days)`: 최근 N일 글 목록, `my_til_count_by_category()`: 과목별 글 개수), 시스템 프롬프트, 평가 질문 | `ai/` 전체(`src/til_ai/`, `tests/`) |
| FE1 | 로그인·회원가입·챗봇 화면, API 클라이언트, 인증 처리 | `app/login`, `app/signup`, `app/chat`, `components/auth`, `components/chat`, `lib/api` |
| FE2 | TIL 목록·상세·작성·수정 화면, 공통 컴포넌트 | `app/tils/**`, `components/til`, `components/common` |

- 공통 파일(`DataSourceConfig`, `SecurityConfig`, `application.properties`, `pom.xml`, `package.json`)은 **BE1 또는 FE1 한 명만** 고친다. 바꿔야 하면 그 사람에게 PR로 요청한다.
- Team Lead는 다섯 명 중 한 명이 겸하며 PR 병합과 통합 테스트를 맡는다.

### 넘겨줄 것 (이 순서를 지켜야 다른 사람이 막히지 않는다)

| 시점 | 누가 → 누구 | 넘기는 것 |
| --- | --- | --- |
| 1일차 오전 | AI → BE1·BE2 | 내부 API 계약(`docs/api.md`의 내부 API 절): 질문·색인·색인 삭제의 요청·응답과 `X-Internal-Token` 규칙 |
| 1일차 점심 | BE1 → 전원 | clone하면 바로 뜨는 프로젝트, 로그인 API, MariaDB 연결 |
| 1일차 오후 | BE1 → BE2 | AI 클라이언트의 색인·색인 삭제 메서드 모양 (속이 비어 있어도 먼저) |
| 1일차 끝 | BE2 → FE2 | Postman으로 확인한 TIL 작성·수정·삭제·상세 API |
| 2일차 오전 초 | BE1·BE2 → AI | Tool이 읽을 `til_post`·`category` 테이블·컬럼 이름 확정 |
| 2일차 오전 초 | BE1 → AI | MariaDB 읽기 전용(SELECT) 계정을 만드는 스크립트(`docker/mariadb/grant-readonly.sh`). 계정 이름·비밀번호는 각자 자기 `.env`에 정하고 이 스크립트로 만든다 |
| 2일차 오전 | AI·BE1 → FE1 | 챗 SSE 이벤트(`progress`, `delta`, `done`의 `{answer, sources:[{postId, title, studyDate}]}`, `error`)와 오류 형식 |

## 4. 지켜야 할 규칙

### 4.1 데이터와 권한

- 모든 TIL은 **본인만** 본다. TIL API는 요청 값이 아니라 로그인 사용자 ID로 조회하고, 남의 글이면 403을 돌려준다.
- RAG 검색에는 질문할 때마다 `member_id == {로그인 사용자}` 필터를 건다. 다른 계정으로 로그인해 내 글이 검색되지 않는지 반드시 확인한다.
- Tool(`@tool`)은 회원 ID를 LLM 인자로 받지 않는다. Spring이 내부 API로 넘긴 회원 ID를 질문마다 그래프 실행 문맥(`context`)으로 Tool에 넘겨서 조회한다.
- BE2는 글 저장·수정이 커밋된 뒤 AI 클라이언트로 `POST /internal/index`를, 삭제가 커밋된 뒤 `DELETE /internal/index/{postId}`를 부른다.
- BE2는 저장·수정 트랜잭션에서 `indexed_at`을 비우고, 색인 API가 204를 돌려주면 채운다. 색인이 실패해도 글 저장은 되돌리지 않고, TIL API는 원래 성공 응답을 돌려준다. Spring은 기동할 때 `indexed_at`이 빈 글을 다시 색인한다.
- 색인 메타데이터는 `member_id`, `post_id`, `title`, `study_date`, `category` 다섯 개다. 본문을 나눈 뒤 조각마다 앞에 `[제목 / 날짜]`를 붙인다.
- 시연용 TIL에서 실명·연락처·토큰·비밀번호는 지우고 넣는다.

### 4.2 Backend

- `controller → service → repository` 3계층을 지킨다. 엔티티를 응답으로 내보내지 않고 DTO로 바꾼다.
- 입력은 `@Valid`로 검증한다. 빈 질문과 길이 초과는 LLM을 부르지 않고 400을 돌려준다.
- 예외는 `@RestControllerAdvice` 한 곳에서 공통 오류 형식으로 바꾼다. 스택 트레이스·SQL을 응답에 넣지 않는다.
- Spring은 AI 서비스를 AI 클라이언트 클래스 한 곳에서만 부른다. 주소는 `AI_SERVICE_URL`, 헤더는 `X-Internal-Token: {AI_INTERNAL_TOKEN}`이다. 요청·응답과 타임아웃은 `docs/api.md`의 내부 API 절을 따른다.
- `/api/chat`은 AI 서비스의 SSE 이벤트를 화면에 그대로 넘기고, `done`을 받은 뒤 대화 기록을 저장한다. AI 서비스 연결이 실패하면 503 `AI_UNAVAILABLE`을 돌려주고, 스트림을 연 뒤 30초 동안 아무것도 받지 못하거나, `done`·`error` 없이 스트림이 끝나면 화면에 `error` 이벤트(`AI_UNAVAILABLE`)를 보낸다. 색인·색인 삭제 호출의 오류는 로그에만 남기고 TIL API 응답을 바꾸지 않는다.
- 테스트에서는 AI 서비스를 부르지 않는다. AI 클라이언트는 `@MockitoBean`으로 대체한다.
- 엔티티는 4개(member, category, til_post, chat_message)이고 1:N 관계는 3개다. 새 엔티티를 더하지 않는다.

### 4.3 AI (Python 서비스 `ai/`)

- Python 3.12, 의존성은 `uv`로 관리한다. 패키지는 `uv add`로만 추가하고 `pyproject.toml`과 `uv.lock`을 함께 커밋한다.
- 패키지 의존 방향은 `api → agents·indexing`, `agents → agentkit·retrieval·db`, `indexing → retrieval`이다. `agentkit`·`retrieval`·`db`는 `agents`·`indexing`·`api`를 import하지 않는다. `retrieval`은 PGvector를 쓰고 til_db(`db/`)는 쓰지 않는다. `fastapi`는 `api/`와 앱을 만드는 `main.py`에서만 import한다.
- 모델 이름과 옵션(temperature, k, 점수 기준)은 `config.py`의 `Settings`와 `.env`로만 바꾼다. `config.py` 밖의 코드에 모델 옵션 값을 직접 쓰지 않는다.
- 최상위 모듈(`config`, `errors`, `schemas`, `db_calls`)은 하위 패키지(`api`, `agents`, `agentkit`, `indexing`, `retrieval`, `db`)를 import하지 않는다. 하위 패키지는 이 모듈들을 import할 수 있다.
- 프롬프트는 에이전트 폴더의 `prompt.md`(학습 튜터는 `ai/src/til_ai/agents/tutor/prompt.md`)에만 둔다. 코드에 프롬프트 문자열을 넣지 않는다. 다만 Tool 설명(독스트링)과 Tool이 모델에게 돌려주는 결과 문구는 Tool 스키마의 일부라 그 Tool 모듈에 두고, 여러 Tool이 함께 쓰는 인자 오류 답은 `agentkit/middleware/tool_call_check.py`에 둔다. 언제 어느 Tool을 부를지는 `prompt.md`에 쓴다.
- 역할은 "학습 튜터"로 고정한다. 내 TIL에 있는 내용만 근거로 답하고, 근거 글의 제목과 날짜를 밝힌다. 없으면 "TIL에 기록이 없다"고 답한다.
- AI 서비스는 memberId를 Spring이 보낸 내부 API 요청에서만 읽는다. AI 서비스는 요청마다 memberId를 그래프 실행 문맥(`context`)으로 Tool에 넘기고, LLM이 채우는 Tool 인자에는 memberId를 넣지 않는다.
- Tool은 `search_my_tils(query, days)`(내 TIL에서 질문과 관련된 조각 검색. `days`를 주면 최근 N일에 공부한 글에서만 찾는다), `my_recent_tils(days)`(최근 N일 글의 제목·과목·날짜), `my_til_count_by_category()`(과목별 글 개수) 세 개다. 어느 Tool을 부를지, 검색어를 바꿔 몇 번 다시 찾을지는 모델이 정한다. 모델 호출과 Tool 실행의 반복은 `create_agent`(LangGraph)가 돌리고, 반복 상한(`Settings`)과 실행할 수 없는 Tool 요청에 대한 오류 답, 모델 호출 전 진행 표시는 `agentkit/middleware/`의 미들웨어가 하나씩 걸고, Tool 실행 전 진행 표시는 각 Tool이 내보낸다. 튜터 그래프는 서버가 기동할 때 한 번 만들고 모든 질문이 함께 쓴다. `search_my_tils`는 PGvector를 읽고, 나머지 두 Tool은 MariaDB를 SELECT 권한만 있는 계정으로 읽는다.
- 벡터 저장소의 `member_id`·`post_id`는 `metadata_columns`로 만든 컬럼에 둔다. 검색은 항상 `member_id`로 거르고, 색인 삭제는 `post_id`로 거른다. 필터 없는 검색 코드는 쓰지 않는다.
- 응답의 `sources`는 검색된 조각의 `post_id`·`title`·`study_date`로 만든다.
- 청크 크기·k·점수 기준을 바꾸면 평가 질문으로 Before/After를 적는다.
- 테스트에서는 실제 OpenAI를 부르지 않는다.
- LangChain 클래스 이름과 인자는 버전마다 바뀐다. 기억에 기대지 말고 설치된 버전의 소스를 확인하고 쓴다.

### 4.4 Frontend

- `app/`에는 라우트 파일(`page`, `layout`, `loading`, `error`)만 둔다. 컴포넌트 폴더(`_components` 포함)를 만들지 않는다.
- `components/common/`은 props만 렌더링한다. API 호출이나 도메인 폴더 import를 하지 않는다. 두 화면 이상에서 쓰면 `common/`으로 옮긴다.
- 백엔드 호출은 `lib/api`의 클라이언트로만 한다. 컴포넌트에서 `fetch`를 직접 쓰지 않는다.
- 마크다운은 `react-markdown`으로 렌더링한다. `dangerouslySetInnerHTML`을 쓰지 않는다.

### 4.5 비밀정보

- `.env`, `.env.local`, API 키, DB 비밀번호, JWT secret은 커밋하지 않는다. 저장소에는 값을 비운 `.env.example`만 둔다.
- OpenAI 키(`OPENAI_API_KEY`)는 AI 서비스만 읽는다. Spring과 화면 코드에서 쓰지 않는다. `NEXT_PUBLIC_`으로 시작하는 변수에는 비밀 값을 넣지 않는다.
- `AI_INTERNAL_TOKEN`은 Spring과 AI 서비스가 같은 값을 쓴다. 두 서버가 모두 저장소 루트의 `.env`를 읽으므로(Spring은 `spring.config.import`로 읽는다) 이 파일에 한 번만 넣는다. 내 PC 안에서만 맞으면 되므로 값은 각자 정한다.
- `.env` 값 가운데 `OPENAI_API_KEY`만 AI 담당에게 받는다. DB 비밀번호, `JWT_SECRET`, `AI_INTERNAL_TOKEN`, 읽기 전용 계정은 각자 정해 넣는다. 받은 키는 저장소·채팅 캡처·발표 자료에 남기지 않는다.
- 키를 로그, 캡처, 발표 자료에 노출하지 않는다.

## 5. Git 브랜치 전략 (develop 통합, main 배포)

| 브랜치 | 용도 | 만드는 곳 | 합치는 곳 |
| --- | --- | --- | --- |
| `develop` | 개발 통합 브랜치. 모든 기능 PR이 여기로 병합된다 | `main` | `main` (배포할 때만) |
| `feature/<담당>-<설명>` | 기능 하나. 예: `feature/be2-til-crud`, `feature/ai-til-index`, `feature/fe1-chat` | `develop` | `develop` |
| `fix/<설명>` | develop 버그 | `develop` | `develop` |
| `main` | 배포 브랜치. 배포·제출할 때만 develop을 합친다. 항상 실행되는 상태 | - | - |
| `hotfix/<설명>` | 배포 후 main에서 발견된 긴급 수정 | `main` | `main`, `develop` |

- 평소 작업은 모두 `develop`에 병합한다. `main`은 배포할 때만 쓴다.
- `main`과 `develop`에 직접 push하지 않는다. 모든 변경은 PR로 들어간다.
- 브랜치 이름은 소문자와 `-`만 쓰고, 앞에 담당(`be1`, `be2`, `fe1`, `fe2`, `ai`)을 붙인다.
- 작업 중에는 `git pull --rebase origin develop`으로 최신을 따라간다. 다른 사람이 쓰는 브랜치는 rebase나 force push하지 않는다.
- 배포할 때는 Team Lead가 `develop → main` PR을 만들고, 통합 테스트(실행·최소 완성선 시연)를 통과한 뒤 merge commit으로 합친다.
- `main`에 합친 뒤 버전 태그(`v1.0.0`, `v1.0.1` …)를 단다.
- 2일차 끝(기능 동결) 뒤에는 `develop`에 새 기능을 합치지 않고, 버그 수정·문서만 합친 뒤 제출 전에 `main`으로 배포한다.

## 6. 커밋과 PR

- 커밋·PR 제목: `type: 설명`. type은 `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `style`(포맷만, CSS 변경 아님)이다. 예: `feat: TIL 수정 시 벡터 재색인`
- 커밋 하나에 변경 하나만 담는다. 개별 평가는 Git 커밋으로 확인하므로 **자기 계정으로 자기 담당 작업을 커밋**한다.
- PR 본문에 바꾼 내용, 확인 방법(Postman 요청·화면 캡처·실행한 명령), 관련 담당자를 적는다.
- PR 전에 통과해야 하는 것:
  - Backend: `./mvnw test` (가능하면 `./mvnw spring-boot:run`으로 기동까지 확인)
  - Frontend: `npm run lint && npm run build`
  - AI 서비스: `cd ai && uv run pytest && uv run ruff check . && uv run ruff format --check .`
  - AI를 바꿨다면: 평가 질문(RAG 4, Tool 4, 둘 다 2, 범위 밖 3)을 돌려 결과를 PR에 적는다
- 리뷰어 1명 이상 승인 후 `develop`으로 squash merge한다. `develop → main` 배포 PR과 hotfix는 merge commit으로 합친다.
- 테스트를 지우거나 건너뛰어 통과시키지 않는다.

## 7. 제출 전 점검 (2일차 오후)

- [ ] 다른 계정으로 로그인했을 때 남의 TIL이 API(403)와 RAG 검색(결과 없음) 둘 다에서 차단된다
- [ ] 글을 수정·삭제하면 예전 내용이 챗봇 답에 나오지 않는다
- [ ] 빈 질문·길이 초과가 400을 돌려주고 LLM을 부르지 않는다
- [ ] 저장소에 키·비밀번호가 없고 `.env.example`이 있다
- [ ] AI 서비스를 내부 토큰 없이 부르면 401이 된다
- [ ] 다른 PC에서 `docker compose up -d --build`(DB와 AI 서비스) → `./mvnw spring-boot:run` → `npm run dev` 순서로 실행된다
