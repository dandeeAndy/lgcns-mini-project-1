# TIL 학습 도우미 · 미니 프로젝트 1

**LG CNS AM Inspire Camp 7기 · Mini Project 1 · 4조**

2026.12.15(화) ~ 12.21(월) · [4조 발표](https://github.com/inspirecamp7/Project_Guide/blob/main/2-1.프로젝트발표_안내.md) 12.21 15:30~15:55

“내가 JPA의 N+1 문제를 어떻게 해결했지?”라고 물으면 학습 튜터가 **내가 쓴 TIL(Today I Learned)**에서 설명을 찾아 제목과 학습 날짜를 보여 줍니다. 출처를 누르면 당시 작성한 글을 다시 읽을 수 있습니다. “이번 주에 뭘 공부했지?”라고 물으면 내 기록을 날짜와 과목별로 확인할 수 있습니다.

[기획서](docs/%E1%84%80%E1%85%B5%E1%84%92%E1%85%AC%E1%86%A8%E1%84%89%E1%85%A5.md) · [팀 작업 규칙](AGENTS.md) · [실행 준비](#실행-준비) · [Git 협업](#git-협업) · [PR 점검](#pr-점검) · [개발 산출물](#개발-산출물)

> **구현 완료 · 마무리 중** · 12월 20일 기준 `develop`에 회원(가입·로그인·계정 찾기·마이페이지·탈퇴), TIL(작성·수정·삭제, 과목·제목·학습 날짜 범위 검색), 학습 튜터(RAG 검색 + 기록 조회 Tool 2개, LangGraph 에이전트)와 글 저장·삭제 때의 자동 색인이 모두 들어 있습니다. 인증·채팅 화면 다듬기(#45)는 리뷰 중이고, 남은 일은 버그 수정·문서·발표 준비입니다.

## 사용 흐름

**가입과 로그인 → 마크다운으로 TIL 작성 → 자동 색인 → 목록에서 검색 → 튜터에게 질문 → 출처에서 원문 확인**

| 질문 예시 | 답을 찾는 방법 | 화면에서 확인할 결과 |
| --- | --- | --- |
| 내가 N+1 해결법을 뭐라고 정리했지? | RAG로 내 글의 관련 문단 검색 | 내 표현을 살린 설명과 원문 링크 |
| 최근 7일 동안 뭐 공부했어? | Tool로 최근 N일의 내 글 조회 | 제목, 과목, 학습 날짜 목록 |
| 가장 많이 기록한 과목은 뭐야? | Tool로 내 글을 과목별 집계 | 과목별 글 수 |
| 최근 7일 동안 쓴 JPA 글을 정리해 줘 | 기간 조회와 문단 검색을 함께 사용 | 기간에 맞는 요약과 출처 |
| 기록하지 않은 주제를 물으면? | 검색 근거 확인 | “TIL에 관련 기록이 없어요”라고 안내하고 작성 권유 |

모든 글과 대화는 작성자만 볼 수 있습니다. 튜터는 웹을 검색하거나 기록에 없는 내용을 추측하지 않습니다. 글 공유·댓글·좋아요, 이미지 업로드, 관리자 화면, 소셜 로그인은 이번 범위에서 제외합니다.

## 팀과 일정

### 담당과 인수인계

4조 업무보고서의 GitHub 계정과 [AGENTS.md](AGENTS.md) 또는 [CLAUDE.md](CLAUDE.md)의 다섯 가지 개발 역할을 기준으로 정리했습니다. 팀장은 PR 병합과 통합 테스트를 조율합니다.

| 역할 | GitHub | 담당 범위 | 연동할 내용 |
| --- | --- | --- | --- |
| BE1 | [@Lemon0610](https://github.com/Lemon0610) | 프로젝트 설정, MariaDB 연결, 인증, CORS, 공통 오류, 과목·대화방·대화 기록, `/api/chat` 중계, AI 클라이언트 | 전원에게 실행 방법과 로그인 API, BE2에 AI 클라이언트 색인 메서드 공유 |
| BE2 | [@lsM1N00](https://github.com/lsM1N00) | TIL CRUD, 검색(과목·제목·학습 날짜 범위)·페이징, 작성자 검사, 커밋 뒤 색인 요청과 기동 재색인 | FE2에 TIL API, AI에 Tool이 읽을 `til_post`·`category` 컬럼 전달 |
| AI | [@Jooman-Lee](https://github.com/Jooman-Lee) | Python AI 서비스: 색인 API, RAG(검색 Tool), 기록 조회 Tool 2개, 프롬프트와 평가 | BE1·BE2에 내부 API 계약, FE1에 SSE 이벤트·출처·오류 예시 전달 |
| FE1 | [@dandeeAndy](https://github.com/dandeeAndy) | 프로젝트·라우팅, 공통 레이아웃, API 클라이언트, 인증, 튜터 | FE2에 로그인 상태와 API 호출 방식 공유 |
| FE2 | [@yuvin00](https://github.com/yuvin00) | 공통 컴포넌트, TIL 목록·상세·작성·수정, 마크다운 | FE1과 공통 UI를 맞추고 BE2와 목록·폼 검증 |

각자 맡은 파일을 변경합니다. `SecurityConfig`, `application.properties`, `pom.xml`, Compose 설정은 BE1이, `package.json`은 FE1이 관리합니다. 공통 설정이 바뀌면 담당자와 먼저 조율합니다.

### 개발 일정과 발표

| 날짜 | 팀이 함께 확인할 결과 |
| --- | --- |
| 12/15(화) | 기획과 API·역할 합의, 색인 인터페이스(내부 API 계약) 공유 |
| 12/16(수) | 1일차. MariaDB 연결과 로그인 API, 각자 맡은 API와 화면이 혼자 동작 |
| 12/17(목) | 2일차. **점심에 로그인 → 내 TIL 목록 → RAG 1건 → Tool 1건을 브라우저에서 시연**하고 종료 시 기능 동결 |
| 12/18(금) | 두 계정으로 데이터 격리, 글 수정·삭제 후 색인, 오류 처리 검증, 평가 질문 Before/After, 다른 PC에서 실행, 문서 7종과 발표 자료 대조 |
| 12/21(월) | 오전 제출본과 시연 환경 최종 확인. 오후 저장소·문서·발표 자료 제출 및 25분 발표 |

매일 15분 동안 완료한 일, 오늘 목표, 막힌 점과 필요한 도움을 공유합니다. 업무보고서에는 **오늘 목표와 완료 작업 / 다음 작업 / 이슈와 지원 요청**을 기록합니다. 기능 동결 후에는 버그 수정, 기존 기능 튜닝, 문서화와 발표 준비에 집중합니다.

## 화면과 API

| 화면 | 경로 | 주요 동작 |
| --- | --- | --- |
| 회원가입 | `/signup` | 아이디·이메일·닉네임·비밀번호 검증, 중복 아이디·이메일·닉네임 안내 |
| 로그인 | `/login` | 아이디·비밀번호로 로그인, 아이디 기억하기, 성공 시 `/tils` 이동 |
| 아이디 찾기 | `/find-id` | 가입 이메일로 가려진 아이디·이메일 확인 |
| 비밀번호 찾기 | `/find-password` | 가입 이메일로 보안키(30분)를 받아 새 비밀번호로 재설정 |
| 내 TIL | `/tils` | 최신 학습일순 10건, 과목 필터, 제목 또는 학습 날짜 범위 검색, 페이지 유지, 색인 상태 표시 |
| TIL 상세 | `/tils/[id]` | 마크다운 원문(표·체크박스·취소선), 체크박스 바로 저장, 수정, 확인 후 삭제 |
| 작성·수정 | `/tils/new`, `/tils/[id]/edit` | 공통 폼, 작성·미리보기 전환, 저장 후 상세로 이동 |
| 학습 튜터 | `/chat` | 지난 대화, 답변 대기·재시도, 출처에서 원문으로 이동 |
| 마이페이지 | `/mypage` | 아이디·이메일 확인, 닉네임 수정, 로그아웃, 회원 탈퇴 (헤더의 닉네임에서 이동) |

<details>
<summary>REST API 21개와 입력·오류 처리 기준</summary>

로컬 서버는 `http://localhost:8080`입니다. 가입·로그인·중복 확인(아이디·이메일·닉네임)·아이디 찾기·비밀번호 재설정을 제외한 요청은 `Authorization: Bearer {accessToken}`으로 인증합니다. 화면은 Next.js 서버를 거쳐 부르고, 토큰은 HttpOnly 쿠키에 둡니다. 요청·응답 상세는 [API 설계서](docs/api.md)에 있습니다.

| 담당 | 메서드 | 경로 | 용도 |
| --- | --- | --- | --- |
| BE1 | POST | `/api/auth/signup` | 회원가입 |
| BE1 | POST | `/api/auth/login` | 로그인 및 JWT 발급 |
| BE1 | POST | `/api/auth/check-username` · `check-email` · `check-nickname` | 가입 화면 중복 확인 |
| BE1 | POST | `/api/auth/find-id` | 아이디 찾기 (가려진 아이디 안내) |
| BE1 | POST | `/api/auth/password-reset/request` · `confirm` | 비밀번호 찾기 (메일 보안키 → 재설정) |
| BE1 | POST | `/api/auth/logout` | 로그아웃 기록 |
| BE1 | GET | `/api/members/me` | 내 정보와 로그인 상태 |
| BE1 | PATCH | `/api/members/me/nickname` | 마이페이지 닉네임 수정 |
| BE1 | POST | `/api/members/me/withdraw` | 마이페이지 회원 탈퇴 |
| BE1 | GET | `/api/categories` | 과목 목록 |
| BE1 | GET | `/api/chat/rooms` | 내 채팅 목록 |
| BE1 | GET | `/api/chat/messages?roomId=` | 대화방 하나의 기록 |
| BE2 | GET | `/api/tils?categoryId=&q=&from=&to=&page=0` | 내 글 필터·검색·학습 날짜 범위·페이징 |
| BE2 | GET | `/api/tils/{id}` | 원문 조회 |
| BE2 | POST | `/api/tils` | 글 작성과 색인 |
| BE2 | PUT | `/api/tils/{id}` | 글 수정과 재색인 |
| BE2 | DELETE | `/api/tils/{id}` | 글과 색인 삭제 |
| BE1 | POST | `/api/chat` | 질문에 대한 답변과 출처 (SSE, AI 서비스로 중계) |

- **회원** — 로그인 아이디는 영문 소문자·숫자·_ 1~20자, 이메일은 100자 이하, 닉네임은 2~20자이며 셋 다 중복을 허용하지 않습니다. 비밀번호는 8~20자이고 영문과 숫자·특수문자를 섞어야 합니다.
- **글** — 제목 1~100자, 본문 1~20,000자입니다. 과목과 오늘까지의 학습 날짜를 필수로 입력합니다. 화면의 첫 페이지는 1, API의 첫 페이지는 0입니다.
- **튜터** — 질문은 공백만으로 구성할 수 없고 최대 500자입니다. 답변 데이터는 `{answer, sources: [{postId, title, studyDate}]}` 형식입니다. 삭제된 출처는 “삭제된 글”로 표시하고 링크를 비활성화합니다.
- **오류** — 입력 오류는 `400`, 인증 만료는 `401`, 다른 회원의 글은 `403`, 없는 글은 `404`, 아이디·이메일·닉네임 중복은 `409`입니다. 회원 탈퇴의 비밀번호 불일치는 로그아웃되지 않도록 `401`이 아닌 `400` `WRONG_PASSWORD`입니다. `429`와 `5xx`는 재시도를 안내합니다. 공통 오류 응답에 SQL과 스택 트레이스를 포함하지 않습니다.

</details>

## 기술 구성

```mermaid
flowchart LR
    UI["Next.js · 3000"] -->|REST + JWT| API["Spring Boot · 8080"]
    API -->|JPA| DB[("MariaDB · 3306")]
    API -->|"내부 API · X-Internal-Token<br/>질문, 글 저장·수정·삭제 색인"| AI["AI 서비스 · FastAPI · 8000"]
    AI -->|내 글 검색, 색인| V[("PostgreSQL + pgvector · 5432")]
    AI -->|조회 Tool 2개 · 읽기 전용| DB
    AI -->|답변 생성, 임베딩| LLM["OpenAI"]
```

| 영역 | 사용 기술과 설계 기준 |
| --- | --- |
| Frontend | Next.js App Router, `react-markdown`. `app/`에는 라우트만 두고 API는 `lib/api`에서 호출합니다. 공통 컴포넌트는 props를 받아 렌더링합니다. |
| Backend | Java 17, Spring Boot 4.0.10, Maven, Spring Data JPA, Spring Security, JWT, BCrypt. Controller → Service → Repository 구조와 DTO, `@Valid`, `@RestControllerAdvice`를 사용합니다. |
| 업무 DB | Spring은 MariaDB DataSource 하나만 씁니다. `member → til_post`, `category → til_post`, `member → chat_room → chat_message`, `member → password_reset_key`는 각각 1:N 관계입니다. |
| 검색 DB | PostgreSQL + pgvector는 AI 서비스만 씁니다(LangChain `PGVectorStore`, 표 `til_chunk`). Spring에는 PGvector 연결과 Spring AI 의존성을 두지 않습니다. |
| AI | Python 3.12 + FastAPI 서비스 `ai/`, LangChain(`langchain`의 `create_agent`, `langchain-openai`, `langchain-postgres`, `langchain-text-splitters`) + LangGraph, `gpt-4o-mini`, `text-embedding-3-small`(1,536차원). 모델 호출과 Tool 실행의 반복은 LangGraph 그래프가 돌리고, 호출 상한·오류 처리·진행 표시는 미들웨어로 나눴습니다(#44). 모델 옵션은 `ai/src/til_ai/config.py`와 `.env`, 시스템 프롬프트는 `ai/src/til_ai/agents/tutor/prompt.md`에서 관리합니다. |

### 내 글만 검색하는 방법

1. **저장·수정** — 글이 커밋되면 BE2의 `TilIndexer`가 BE1의 `AiClient.index()`로 AI 서비스 `POST /internal/index`를 부릅니다. AI 서비스는 본문을 나누고 조각마다 `[제목 / 날짜]`를 붙여 임베딩한 뒤, 같은 글의 예전 조각을 지우고 새로 저장합니다. 조각에는 `member_id`, `post_id`, `title`, `study_date`, `category`를 둡니다.
2. **질문** — Spring이 JWT로 확인한 회원 번호만 AI 서비스에 보냅니다. AI 서비스는 질문마다 그 번호를 튜터 그래프의 실행 문맥으로 Tool에 넘겨, 벡터 검색은 항상 `member_id`로 거르고 기록 조회 Tool도 그 회원의 글만 읽습니다. 모델이 채우는 Tool 인자에는 회원 번호가 없고, 화면이나 모델이 고른 회원 번호는 쓰지 않습니다.
3. **출처·삭제** — 검색된 조각의 메타데이터로 출처를 만듭니다. 글을 삭제하면 `DELETE /internal/index/{postId}`로 색인을 지우고 기존 대화 기록은 보존합니다. 색인에 실패한 글은 `indexed_at`을 비워 두고 Spring이 다시 켜질 때 재색인합니다.

## 실행 준비

### 저장소 받기

```bash
git clone --branch develop https://github.com/dandeeAndy/lgcns-mini-project-1.git
cd lgcns-mini-project-1
```

Java 17, Docker Compose, Node.js와 npm을 준비합니다. 저장소 루트에서 [환경변수 양식](.env.example)을 복사해 `.env`를 만들고 값을 채웁니다(`cp .env.example .env`). `docker compose`, 백엔드, AI 서비스가 모두 이 파일 하나를 읽습니다.

| 환경변수 | 사용처 |
| --- | --- |
| `MARIADB_ROOT_PASSWORD`, `TIL_DB_HOST`, `TIL_DB_PORT`, `TIL_DB_NAME`, `TIL_DB_USERNAME`, `TIL_DB_PASSWORD` | MariaDB 컨테이너 생성과 백엔드 연결. 저장소 루트 `.env` 하나를 `docker compose`와 백엔드가 함께 읽습니다. 내 PC의 3306을 다른 DB가 쓰면 `TIL_DB_PORT`만 바꿉니다 |
| `VECTOR_DB_USERNAME`, `VECTOR_DB_PASSWORD`, `VECTOR_DB_PORT` | PGvector 컨테이너와 AI 서비스의 연결. `VECTOR_DB_PASSWORD`가 비어 있으면 `docker compose` 명령이 모두 실패 |
| `JWT_SECRET`, `JWT_EXPIRATION_MINUTES` | JWT 서명(32자 이상)과 수명(기본 60분) |
| `AI_INTERNAL_TOKEN`, `AI_SERVICE_URL` | Spring과 AI 서비스가 같은 값을 쓰는 내부 토큰, AI 서비스 주소(비우면 `http://localhost:8000`) |
| `OPENAI_API_KEY` | AI 서비스의 채팅과 임베딩 요청. Spring과 화면은 읽지 않음 |
| `TIL_DB_READONLY_USERNAME`, `TIL_DB_READONLY_PASSWORD` | AI 서비스의 기록 조회 Tool이 쓰는 MariaDB 읽기 전용(SELECT) 계정. 비밀번호는 영문·숫자로 만듭니다 |

`.env`, `.env.local`, 토큰, 비밀번호, 키가 포함된 업무 자료는 커밋하지 않습니다. `NEXT_PUBLIC_` 변수, 로그, 화면 캡처, PR, 발표 자료에도 비밀 값을 넣지 않습니다. 시연에 쓰는 TIL에서는 실명과 연락처를 제거합니다.

### 기동 순서

터미널 세 개를 각각 저장소 루트에서 시작합니다. `.env`가 없으면 `.env.example`을 복사해 값을 채웁니다.

| 순서 | 작업 | 명령 | 확인 |
| --- | --- | --- | --- |
| 1 | DB·AI 서비스 시작 | `docker compose up -d --build` 후 `docker compose ps` | MariaDB, Mailpit(비밀번호 재설정 메일함, http://localhost:8025), pgvector, AI 서비스(8000) 컨테이너 상태 |
| 2 | 서버 시작 | `cd backend` 후 `./mvnw spring-boot:run` | 8080 포트, MariaDB 연결과 로그인 응답 |
| 3 | AI 기록 조회 권한(처음 한 번) | 서버가 테이블을 만든 뒤 `docker exec til-mariadb sh /scripts/grant-readonly.sh` | "읽기 전용 계정 준비 완료" 출력 |
| 4 | 화면 시작 | `cd frontend` 후 처음에 `npm install`, 이어서 `npm run dev` | `http://localhost:3000/login` 접속 |

12/18 이전에 만든 MariaDB는 TIL 본문 컬럼이 TINYTEXT(255바이트)라 한글 약 85자가 넘는 글이 저장되지 않았습니다. 최신 `develop`으로 서버를 한 번 켜면 `ddl-auto=update`가 컬럼을 MEDIUMTEXT로 바꾸므로 따로 할 일은 없습니다. 바뀌었는지 보려면 아래 명령에서 `mediumtext`가 나오는지 확인합니다(Windows PowerShell은 앞의 `echo`를 빼고 문자열만 씁니다).

```bash
echo "SELECT DATA_TYPE FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='til_post' AND column_name='content';" | docker exec -i til-mariadb sh -c 'mariadb -u$MARIADB_USER -p$MARIADB_PASSWORD $MARIADB_DATABASE'
```

실행이 안 될 때 먼저 볼 것:

- `docker compose ps`에서 `til-ai`가 `Restarting`이면 `docker compose logs --tail 40 ai`로 원인을 봅니다. `OPENAI_API_KEY`가 비어 있거나, PGvector 비밀번호가 맞지 않는(`password authentication failed`) 경우가 많습니다.
- `.env`를 고친 뒤에는 `docker compose restart`가 아니라 `docker compose up -d`로 컨테이너를 다시 만듭니다. Spring도 다시 켜야 바뀐 값을 읽습니다.
- `ai/` 코드가 바뀐 `develop`을 받았으면 `docker compose up -d --build`로 AI 이미지를 다시 만듭니다. 다시 만들지 않으면 예전 코드가 계속 돕니다.
- PGvector는 데이터 볼륨을 처음 만들 때의 `VECTOR_DB_PASSWORD`만 기억합니다. 나중에 `.env`의 값을 바꿨다면 `docker exec til-pgvector sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "ALTER USER \"$POSTGRES_USER\" PASSWORD '\''$POSTGRES_PASSWORD'\''"'`로 DB 안의 비밀번호를 `.env`에 맞춥니다(볼륨을 지우면 이미 색인된 글이 검색에서 빠집니다).
- Spring 로그에 `[TIL 기동 재색인] AI 서비스에 연결할 수 없어 건너뜀`이 보이면 AI 서비스를 살린 뒤 Spring을 다시 켭니다. 색인되지 않은 글은 그때 다시 보냅니다.

Windows PowerShell에서는 `./mvnw` 대신 `.\mvnw.cmd`를 사용합니다. 로컬 CORS 허용 주소는 `http://localhost:3000`입니다. 첫 실행 후 테스트 계정으로 TIL을 한 건 작성하고 목록의 “반영 완료” 표시와 튜터 출처를 확인합니다.

## Git 협업

기본 브랜치는 **`develop`**, 배포·제출 브랜치는 **`main`**입니다. [기능 이슈](https://github.com/dandeeAndy/lgcns-mini-project-1/issues/new?template=feature.md)에 담당자, 완료 목표, 연동 대상과 확인 방법을 적습니다. [버그 이슈](https://github.com/dandeeAndy/lgcns-mini-project-1/issues/new?template=bug.md)에는 실행 환경, 재현 순서, 기대 결과와 실제 결과를 남깁니다.

| 작업 | 시작 브랜치 | 작업 브랜치 예시 | PR 대상 | 병합 방식 |
| --- | --- | --- | --- | --- |
| 기능 | `develop` | `feature/be2-til-crud` | `develop` | Squash and merge |
| 버그 수정 | `develop` | `fix/fe1-login-error` | `develop` | Squash and merge |
| 배포·제출 | `develop` | `develop` 그대로 사용 | `main` | Create a merge commit |
| 배포 후 긴급 수정 | `main` | `hotfix/be1-token-expiry` | `main`과 `develop` 각각 | Create a merge commit |

브랜치 이름은 `feature/<담당>-<설명>`처럼 작성합니다. 담당은 `be1`, `be2`, `ai`, `fe1`, `fe2`를 사용하고 설명은 영문 소문자와 하이픈으로 작성합니다.

### 작업 예시

```bash
git switch develop
git pull --ff-only origin develop
git switch -c feature/be2-til-crud

# 작업 후 새 파일은 git add <파일경로>로 하나씩 추가합니다.
git status
git add -p
git diff --cached
git commit -m "feat: TIL 작성과 수정 API 구현"
git push -u origin feature/be2-til-crud
```

- 본인 작업 브랜치에서 `git pull --rebase origin develop`으로 최신 변경을 반영합니다. 이미 올린 **개인 브랜치**를 rebase한 경우에만 원격 변경을 확인하고 `git push --force-with-lease`를 사용합니다. 다른 사람의 브랜치와 공유 브랜치는 rebase하거나 강제 푸시하지 않습니다.
- 자기 계정으로 변경 하나당 커밋 하나를 만듭니다. 커밋과 PR 제목은 `type: 설명` 형식입니다. `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `style`을 사용합니다. `style`은 코드 포맷 변경에만 사용합니다.
- 배포할 때 팀장이 [develop → main 변경 내역](https://github.com/dandeeAndy/lgcns-mini-project-1/compare/main...develop)을 확인하고 PR을 엽니다. 통합 테스트와 최소 시연을 통과하면 병합하고 `main`에 `v1.0.0`, `v1.0.1`처럼 버전 태그를 붙입니다.

### GitHub 보호 규칙

[protect-develop](https://github.com/dandeeAndy/lgcns-mini-project-1/rules/29566048)과 [protect-main](https://github.com/dandeeAndy/lgcns-mini-project-1/rules/29566271)은 2026년 12월 15일에 활성화했습니다.

| 항목 | 두 브랜치에 적용하는 규칙 |
| --- | --- |
| 브랜치 보호 | 직접 push, 강제 push, 브랜치 삭제 금지. 우회 권한을 부여한 대상 없음 |
| 리뷰 | PR 작성자 외에 쓰기 권한이 있는 리뷰어 **1명 이상**의 `Approve` 필요. 검토할 변경을 추가하면 기존 승인이 취소되어 재승인 필요 |
| 대화 | 모든 리뷰 대화를 해결한 뒤 병합. 일반 댓글만으로는 승인되지 않음 |
| 예외 | 사람이 참여하지 않고 Copilot이 단독으로 연 PR에는 승인 1명 추가 필요 |
| 병합 버튼 | `develop`은 Squash와 Merge, `main`은 Merge만 허용. 작업별 선택은 위 표를 따름 |

Rebase merge, 자동 병합, 병합 후 브랜치 자동 삭제는 꺼져 있습니다. Code Owner 승인과 마지막 푸시 작성자 이외의 추가 승인 요건은 없습니다. 현재 GitHub Actions 워크플로와 필수 상태 검사가 없으므로 담당자가 아래 검증 결과를 PR에 남깁니다. Vercel 미리보기가 생성되더라도 팀원의 승인이 필요합니다.

## PR 점검

[PR 양식](.github/pull_request_template.md)에 담당 기능, 설계 이유, 관련 이슈·담당자, API와 문서 변경, **정상 동작·실패 사례·미확인 항목**을 적습니다. 실행 명령, Postman 응답이나 화면 캡처로 재현할 수 있게 합니다.

| 변경 범위 | PR을 열기 전에 확인할 내용 |
| --- | --- |
| Backend | `backend/`에서 `./mvnw test` 실행. 가능하면 서버 기동과 대표 API도 확인 |
| Frontend | `frontend/`에서 `npm run lint && npm run build` 실행. 로그인, 로딩·빈 목록·오류 화면 확인. Next.js→Spring 연동은 `npm run test:api`(14묶음, 먼저 `backend/`에서 `./mvnw -Dspring.profiles.active=test package`)로 확인 |
| AI | **13문항** 실행. RAG 4개, Tool 4개, 혼합 2개, 범위 밖 3개의 기대 동작과 실제 결과 기록 |
| 문서 | 상대 링크, 명령, 경로, 명세와 실제 설정의 일치 여부 확인 |

테스트를 삭제하거나 건너뛰어 통과시키지 않습니다. 리뷰어는 입력 검증, 본인 데이터 접근 범위, 공통 파일 변경, 비밀정보와 빌드 결과물 포함 여부를 확인합니다. 작성자는 수정 요청을 반영하고 재검토를 요청합니다.

### 통합 시연과 검증 목표

- [ ] 새 PC에서 제출용 `main`을 복제하고 DB, 서버, 화면을 순서대로 실행합니다.
- [ ] 계정 A로 가입·로그인하고 TIL을 작성합니다. 목록의 과목·검색어·페이지가 새로고침 후에도 유지됩니다.
- [ ] “내가 정리한 N+1 해결법은?”의 출처에서 원문을 열고 “최근 7일 동안 뭘 썼어?”의 답을 실제 목록과 대조합니다.
- [ ] 계정 B에서 A의 글은 목록·검색·Tool에 나오지 않고, 상세 API는 `403`을 반환하며 RAG도 해당 글을 찾지 못합니다.
- [ ] 수정 전 내용과 삭제한 글이 새 답변에 인용되지 않습니다. 이전 대화의 삭제된 출처는 열리지 않습니다.
- [ ] 공백 또는 500자 초과 질문은 모델 호출 전에 `400`으로 차단됩니다. 기록이 없거나 범위 밖인 질문에는 답을 지어내지 않습니다.
- [ ] AI 평가 중 범위 안 **10문항에서 8개 이상**이 올바른 검색·조회 방식을 사용합니다. 범위 밖 3문항은 별도로 확인합니다. 청크 크기, `topK`, 임계값을 조정하면 같은 질문의 변경 전후 결과를 남깁니다.

## 개발 산출물

구현 범위는 [TIL 기획서](docs/%E1%84%80%E1%85%B5%E1%84%92%E1%85%AC%E1%86%A8%E1%84%89%E1%85%A5.md)와 [AGENTS.md](AGENTS.md)를 따릅니다.

제출용 개발 산출물 7종은 [`산출물/`](%EC%82%B0%EC%B6%9C%EB%AC%BC) 폴더에 [강사 산출물 템플릿](https://github.com/inspirecamp7/Project_Guide/tree/main/0.%EA%B0%9C%EB%B0%9C%EC%82%B0%EC%B6%9C%EB%AC%BC%EB%AC%B8%EC%84%9C%ED%85%9C%ED%94%8C%EB%A6%BF)과 같은 파일 이름·목차로 둡니다. 12월 20일 `develop`(#44까지)과 리뷰 중인 #45의 코드에 맞춰 채웠고, 템플릿이 전제한 Spring AI 항목은 같은 역할의 Python AI 서비스 구성으로 적었습니다.

| 산출물 | 담은 내용 |
| --- | --- |
| [1.프로젝트계획서.md](%EC%82%B0%EC%B6%9C%EB%AC%BC/1.%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8%EA%B3%84%ED%9A%8D%EC%84%9C.md) | 목적, 팀 구성(5명), 기술 스택, Day 1~5 일정, 주요 기능과 AI 챗봇 3요소, 보안 기본 사항, 성공 기준 |
| [2.시스템아키텍쳐설계서.md](%EC%82%B0%EC%B6%9C%EB%AC%BC/2.%EC%8B%9C%EC%8A%A4%ED%85%9C%EC%95%84%ED%82%A4%ED%85%8D%EC%B3%90%EC%84%A4%EA%B3%84%EC%84%9C.md) | 구성도와 포트, 기술 스택·버전, 컴포넌트 구조(Frontend·Backend·AI 서비스), 데이터 플로우, 보안 설계 |
| [3. 데이터베이스 설계서.md](%EC%82%B0%EC%B6%9C%EB%AC%BC/3.%20%EB%8D%B0%EC%9D%B4%ED%84%B0%EB%B2%A0%EC%9D%B4%EC%8A%A4%20%EC%84%A4%EA%B3%84%EC%84%9C.md) | ERD, 공통·업무 테이블 6개, JPA 연관관계, PGvector 조각 표, 인덱스, 초기 데이터 |
| [4. API설계서.md](%EC%82%B0%EC%B6%9C%EB%AC%BC/4.%20API%EC%84%A4%EA%B3%84%EC%84%9C.md) | 기본 정보, 공통 규격, API 목록, 인증·업무·AI API, Spring↔AI 내부 API, 외부 API(OpenAI) |
| [5. Backend개발명세서.md](%EC%82%B0%EC%B6%9C%EB%AC%BC/5.%20Backend%EA%B0%9C%EB%B0%9C%EB%AA%85%EC%84%B8%EC%84%9C.md) | 구조, 주요 설정(MariaDB DataSource 1개), 주요 클래스, 인증·인가, 검증·예외, 페이징, AI 연동, 테스트 |
| [6. Frontend개발명세서.md](%EC%82%B0%EC%B6%9C%EB%AC%BC/6.%20Frontend%EA%B0%9C%EB%B0%9C%EB%AA%85%EC%84%B8%EC%84%9C.md) | 기술 스택, 구조, 환경 설정, 페이지, 컴포넌트, 상태 관리, API 연동, AI 응답(SSE) 표시 |
| [7. AI모듈연동명세서.md](%EC%82%B0%EC%B6%9C%EB%AC%BC/7.%20AI%EB%AA%A8%EB%93%88%EC%97%B0%EB%8F%99%EB%AA%85%EC%84%B8%EC%84%9C.md) | 기술 스택, 의존성, 환경 설정, 모델 구성, 프롬프트 설계, RAG, Tool, 확장 기능, 오류·비용, AI 보안 |

팀이 개발 중에 보는 작업 문서는 `docs/`에 따로 있습니다. 계약과 규칙이 바뀌면 이쪽을 먼저 고치고, 제출 전에 산출물에 반영합니다.

| 팀 문서 | 볼 때 |
| --- | --- |
| [기획서](docs/%E1%84%80%E1%85%B5%E1%84%92%E1%85%AC%E1%86%A8%E1%84%89%E1%85%A5.md) | 화면, 동작, 문구, 정책 |
| [kickoff.md](docs/kickoff.md) | 역할, 넘겨준 것, 일정, 기능별 상태 |
| [design.md](docs/design.md) | 구성도, 요청별 데이터 흐름, 접근 정책 |
| [database.md](docs/database.md) | 테이블, 컬럼, 연관관계, PGvector 조각 표 |
| [api.md](docs/api.md) | 화면·Spring API 계약, 학습 튜터 SSE, Spring↔AI 내부 API |
| [backend.md](docs/backend.md) | 패키지, 설정, 인증·인가, AI 서비스 호출, 테스트 |
| [frontend.md](docs/frontend.md) | 페이지, 컴포넌트, 상태 관리, API 연동, 화면 문구 |
| [ai.md](docs/ai.md) | 프롬프트, RAG, Tool, Vector DB, 평가 질문 |
| [fe1-api-verification.md](docs/fe1-api-verification.md) | 화면별 Next.js→Spring API 연결 현황과 `npm run test:api` 검증 결과 (#39) |

<details>
<summary>팀 참고 자료를 적용한 범위</summary>

| 자료 | 적용한 내용 |
| --- | --- |
| 4조 업무보고서 | 팀 계정과 담당 역할, 일별 목표·완료 작업·도움 요청 |
| 요구사항 명세서(Word) | 화면과 호출 API, 저장할 데이터를 연결하는 구성 |
| 요구사항 명세서(Markdown) | 사용자 동작별 성공·실패 조건, 질문 유형별 기대 답변과 권한 검증 |
| 기술정의서 | 인증·오류 규약, 검색과 조회 도구의 역할 구분, 환경 설정과 테스트 순서 |

쇼핑몰 예시의 상품·주문 기능과 단일 DB 구성은 적용하지 않습니다. TIL의 데이터 접근 범위와 기술 선택은 팀 작업 규칙을 따릅니다.

</details>

[발표 점검표](docs/presentation.md)에 맞춰 **소개 4분 → 시연 6분 → 구현·개선 5분 → 팀원 소감 6분 → 질의응답 4분**으로 준비합니다. 저장소 URL과 실행 가능한 README, 빈 환경변수 예시, 산출물 7종, 발표 자료(PPT 또는 PDF)를 제출합니다. 데모 영상은 선택입니다.

팀 결과물은 백엔드 40점, 프론트엔드 30점, AI 20점, 설계·문서 10점입니다. 최종 평가는 팀 30%와 개인 70%(기여도 30%, 이해도 30%, 협업 10%)입니다. 각자 맡은 코드와 설계 이유, 검증 결과를 설명할 수 있도록 커밋과 리뷰 기록을 남깁니다.

[강사 프로젝트 가이드](https://github.com/inspirecamp7/Project_Guide/blob/main/1-1프로젝트_가이드.md) · [평가표](https://github.com/inspirecamp7/Project_Guide/blob/main/1-2.프로젝트_평가표.md) · [GitHub 리뷰 규칙 참고](https://docs.github.com/en/rest/orgs/rules)
