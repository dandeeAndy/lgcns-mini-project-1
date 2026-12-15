# CLAUDE.md – TIL 학습 도우미

Claude Code가 이 저장소에서 작업할 때 읽는 파일이다. 팀 규칙과 Claude 작업 규칙이 모두 여기 있으므로 이 파일만 보면 된다. 기준 문서는 팀 작업 지도(TIL 학습 도우미 2일 완성 작업 지도)와 `inspirecamp7/Project_Guide`의 `1-1프로젝트_가이드.md`다. 이 파일과 작업 지도에 없는 기능은 만들지 않는다.

## 0. This is NOT the Next.js you know

이 버전의 Next.js는 바뀐 점이 많아서 API, 규칙, 파일 구조가 학습 데이터와 다를 수 있다. 프론트엔드 코드를 쓰기 전에 `frontend/node_modules/next/dist/docs/`에서 관련 가이드를 먼저 읽고, deprecation 안내를 따른다.

## 1. 프로젝트 한 줄 요약

내가 쓴 TIL을 게시판에 올리면, 챗봇이 **내 글만** 근거로 학습 내용을 다시 설명해 준다. 글을 저장·수정·삭제하면 벡터 색인도 같이 바뀐다.

- 최소 완성선(2일차 점심): 로그인 → 내 TIL 목록 → RAG "내가 정리한 N+1 해결법" → Tool "이번 주 쓴 TIL"
- 2일차 끝에 기능을 동결한다. 그 뒤에는 버그 수정, 문서, 튜닝, 발표 준비만 한다.

## 2. 기술 스택 (바꾸지 않는다)

| 영역 | 기술 |
| --- | --- |
| Backend | Spring Boot 4.0.10, Java 17, Maven, Spring Security + JWT (BCrypt), Spring Data JPA |
| AI | Spring AI 2.0.3: `ChatClient`, `PgVectorStore`, `TokenTextSplitter`, `@Tool` |
| LLM · 임베딩 | OpenAI `gpt-4o-mini`, `text-embedding-3-small` (1536차원) |
| DB | MariaDB :3306 (JPA, 기본 DataSource), PGvector :5432 (VectorStore, 두 번째 DataSource) |
| Frontend | Next.js (App Router), `react-markdown` |
| 실행 | Docker Compose (MariaDB, PGvector) |

- 웹 검색 등 외부 실시간 데이터는 쓰지 않는다.
- 엔티티는 4개(member, category, til_post, chat_message)이고 1:N 관계는 3개다. 새 엔티티를 더하지 않는다.

## 3. 담당과 파일 소유권

각자 맡은 파일만 고친다. 다른 사람 영역은 PR이나 메시지로 요청한다.

| 담당 | 맡는 일 | 주로 고치는 곳 |
| --- | --- | --- |
| BE1 (공통 기반) | 프로젝트 생성, `DataSourceConfig`, 회원가입·로그인 JWT, CORS, 공통 오류 응답, Category, ChatMessage, `/api/members/me`, `/api/categories`, `/api/chat/messages` | `config/`, `security/`, `exception/`, `member/`, `category/`, `chat/`, `pom.xml`, `application.properties`, `docker-compose.yml` |
| BE2 (TIL 글) | TilPost 엔티티, 작성·수정·삭제·상세·목록 API, 소유자 검증, Tool용 조회 메서드 | `til/` (엔티티, Repository, Service, Controller, DTO) |
| AI | 색인 서비스, RAG 챗 API, `@Tool` 2개, 시스템 프롬프트, 평가 질문 | `ai/` (`TilIndexService`, `TilChatService`, `TilTools`, `ChatService`, `ChatController`), `resources/prompts/` |
| FE1 | 로그인·회원가입·챗봇 화면, API 클라이언트, 인증 처리 | `app/login`, `app/signup`, `app/chat`, `components/auth`, `components/chat`, `lib/api` |
| FE2 | TIL 목록·상세·작성·수정 화면, 공통 컴포넌트 | `app/tils/**`, `components/til`, `components/common` |

- 공통 파일(`DataSourceConfig`, `SecurityConfig`, `application.properties`, `pom.xml`, `package.json`)은 **BE1 또는 FE1 한 명만** 고친다. 바꿔야 하면 그 사람에게 PR로 요청한다.
- Team Lead는 다섯 명 중 한 명이 겸하며 PR 병합과 통합 테스트를 맡는다.

### 넘겨줄 것 (이 순서를 지켜야 다른 사람이 막히지 않는다)

| 시점 | 누가 → 누구 | 넘기는 것 |
| --- | --- | --- |
| 1일차 오전 | AI → BE2 | `TilIndexService.index(post)`, `remove(postId)` 메서드 모양 (속이 비어 있어도 먼저) |
| 1일차 점심 | BE1 → 전원 | clone하면 바로 뜨는 프로젝트, 로그인 API, DataSource 2개 연결 |
| 1일차 끝 | BE2 → FE2 | Postman으로 확인한 TIL 작성·수정·삭제·상세 API |
| 2일차 오전 초 | BE2 → AI | Tool용 조회 메서드: 최근 N일 글 목록, 과목별 글 개수 |
| 2일차 오전 | AI → FE1 | 챗 응답 형식 `{answer, sources:[{postId, title, studyDate}]}`와 오류 형식 |

## 4. 작업 시작 전에

1. 요청한 사람의 담당(BE1, BE2, AI, FE1, FE2)을 확인한다. 모르면 먼저 묻는다. 담당 밖 파일은 고치지 않고, 바꿀 내용만 정리해서 알려준다.
2. 현재 브랜치를 확인한다(`git branch --show-current`). `main`이나 `develop`이면 작업하지 않고 `feature/<담당>-<설명>` 브랜치를 만들자고 제안한다.
3. 기능이 작업 지도와 이 파일에 있는지 확인한다. 없는 기능(새 엔티티, 웹 검색, 스트리밍, Refresh Token 등)은 만들지 않고 먼저 묻는다.
4. 설계 근거는 `docs/` 산출물에서 찾는다. 코드와 문서가 다르면 임의로 고르지 말고 알려준다.

| 문서 | 볼 때 |
| --- | --- |
| `docs/1.프로젝트계획서.md` | 일정, 역할, 최소 완성선 |
| `docs/2.시스템_아키텍처_설계서.md` | 저장 → 색인, 질문 → 답변 흐름 |
| `docs/3.데이터베이스_설계서.md` | 테이블, 컬럼, 연관관계, vector_store |
| `docs/4.API_설계서.md` | URL, 요청·응답 JSON, 오류 형식 |
| `docs/5.Backend_개발_명세서.md` | 패키지 구조, DataSource 2개, Security |
| `docs/6.Frontend_개발_명세서.md` | 페이지, 컴포넌트, `lib/api` |
| `docs/7.AI모듈연동명세서.md` | 프롬프트, RAG 필터, Tool, 평가 질문 |

## 5. 자주 쓰는 명령

```bash
# DB (MariaDB :3306, PGvector :5432)
docker compose up -d
docker compose ps

# Backend
cd backend
./mvnw spring-boot:run
./mvnw test
./mvnw test -Dtest=TilServiceTest          # 한 클래스만

# Frontend
cd frontend
npm run dev                                 # http://localhost:3000
npm run lint && npm run build
```

- 실패한 테스트를 고칠 때는 실패한 것만 다시 돌린다. PR 직전에 전체를 한 번 돌린다.
- `.env`가 없어서 기동이 안 되면 `.env.example`을 복사하라고 안내한다. 값을 대신 만들어 넣지 않는다.

## 6. 코드 규칙

### 6.1 데이터와 권한

- 모든 TIL은 **본인만** 본다. TIL API는 요청 값이 아니라 로그인 사용자 ID로 조회하고, 남의 글이면 403을 돌려준다.
- 로그인 사용자는 `SecurityUtil.currentMemberId()`로만 얻는다. 요청 파라미터나 Tool 인자로 받지 않는다.
- RAG 검색에는 질문할 때마다 `member_id == {로그인 사용자}` 필터를 건다. 필터 없는 검색 코드는 작성하지 않는다. 다른 계정으로 로그인해 내 글이 검색되지 않는지 반드시 확인한다.
- BE2는 글을 저장·수정한 뒤 `TilIndexService.index(post)`를, 삭제한 뒤 `remove(postId)`를 부른다. 색인이 실패하면 `indexed_at`을 비워 두고, 앱 시작 때 다시 색인한다.
- 색인 메타데이터는 `member_id`, `post_id`, `title`, `study_date` 네 개다. 본문 앞에 `[제목 / 날짜]`를 붙여 나눈다.
- 시연용 TIL에서 실명·연락처·토큰·비밀번호는 지우고 넣는다.

### 6.2 Backend

- Spring Boot **4.0.10** 기준이다. 3.x 예제를 그대로 쓰지 않는다. 예를 들어 `DataSourceProperties`는 `org.springframework.boot.jdbc.autoconfigure` 패키지에 있다.
- `DataSourceConfig`는 가이드 2.7절 템플릿 그대로 쓴다.
  - MariaDB가 `@Primary`이고, PGvector는 `vector.datasource.*`로 연결한다.
  - `PgVectorStore` 빈 이름은 `tilVectorStore`다. `vectorStore`로 짓지 않는다.
  - `spring.ai.vectorstore.pgvector.*` 속성은 적용되지 않으니 추가하지 않는다.
- `controller → service → repository` 3계층을 지킨다. 엔티티를 응답으로 내보내지 않고 DTO로 바꾼다.
- 엔티티 연관관계는 모두 `FetchType.LAZY`로 둔다. 목록은 `Page`와 `PageResponse`로 돌려준다.
- 입력은 `@Valid`로 검증한다. 빈 질문과 길이 초과는 LLM을 부르지 않고 400을 돌려준다.
- 예외는 `@RestControllerAdvice` 한 곳에서 공통 오류 형식으로 바꾼다. 새 예외는 `ErrorCode`에 추가한다. 스택 트레이스와 SQL을 응답에 넣지 않는다.

### 6.3 AI

- Spring AI **2.0.3** 기준이다. 클래스·상수 이름(`QuestionAnswerAdvisor`, `FILTER_EXPRESSION`, `RETRIEVED_DOCUMENTS` 등)이 기억과 다를 수 있다. 확실하지 않으면 의존성 소스나 공식 문서를 확인하고 쓴다.
- 모델 이름과 옵션(temperature, topK, threshold)은 `application.properties`에만 둔다.
- 프롬프트는 `resources/prompts/system.st`에만 둔다. 자바 코드에 프롬프트 문자열을 하드코딩하지 않는다.
- 역할은 "학습 튜터"로 고정한다. 내 TIL에 있는 내용만 근거로 답하고, 근거 글의 제목과 날짜를 밝힌다. 없으면 "TIL에 기록이 없다"고 답한다.
- 응답의 `sources`는 검색된 문서 metadata의 `post_id`·`title`·`study_date`로 만든다.
- 청크 크기·topK·threshold를 바꾸면 평가 질문으로 Before/After를 적는다.
- 테스트에서는 실제 OpenAI를 부르지 않는다. `TilIndexService`와 `TilChatService`는 `@MockitoBean`으로 대체한다.

### 6.4 Frontend

- 코드를 쓰기 전에 `frontend/node_modules/next/dist/docs/`에서 해당 가이드를 먼저 읽는다(0절).
- `app/`에는 라우트 파일(`page`, `layout`, `loading`, `error`)만 둔다. 컴포넌트 폴더(`_components` 포함)를 만들지 않고, 컴포넌트는 `components/<도메인>/`에 둔다.
- `components/common/`은 props만 렌더링한다. API 호출이나 도메인 폴더 import를 하지 않는다. 두 화면 이상에서 쓰면 `common/`으로 옮긴다.
- 백엔드 호출은 `lib/api` 클라이언트와 `services/`로만 한다. 컴포넌트에서 `fetch`를 직접 쓰지 않는다.
- 마크다운은 `react-markdown`으로 렌더링한다. `dangerouslySetInnerHTML`을 쓰지 않는다.

### 6.5 비밀정보

- `.env`, `.env.local`, API 키, DB 비밀번호, JWT secret은 커밋하지 않는다. 저장소에는 값을 비운 `.env.example`만 둔다.
- 비밀 파일을 읽어서 출력하거나, 그 값을 코드·커밋·PR 본문에 넣지 않는다.
- OpenAI 키는 Backend의 `OPENAI_API_KEY`에만 둔다. `NEXT_PUBLIC_`으로 시작하는 변수에는 비밀 값을 넣지 않는다.
- 키를 로그, 캡처, 발표 자료에 노출하지 않는다.

## 7. Git 브랜치 전략 (develop 통합, main 배포)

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

## 8. 커밋과 PR

- 커밋·PR 제목은 `type: 설명` 형식이다. type은 `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `style`(포맷만, CSS 변경 아님)이다. 예: `feat: TIL 수정 시 벡터 재색인`
- 커밋 하나에 변경 하나만 담는다. 개별 평가는 Git 커밋으로 확인하므로, 사용자가 **자기 계정으로 자기 담당 작업을 커밋**하게 둔다.
- PR 본문에는 바꾼 내용, 확인 방법(Postman 요청, 화면 캡처, 실행한 명령), 관련 담당자를 적는다.
- PR 전에 통과해야 하는 것:
  - Backend: `./mvnw test` (가능하면 `./mvnw spring-boot:run`으로 기동까지 확인)
  - Frontend: `npm run lint && npm run build`
  - AI를 바꿨다면: 평가 질문(RAG 4, Tool 4, 둘 다 2, 범위 밖 3)을 돌려 결과를 PR에 적는다
- 리뷰어 1명 이상 승인 후 `develop`으로 squash merge한다. `develop → main` 배포 PR과 hotfix는 merge commit으로 합친다.

## 9. 하지 말아야 할 것

- 테스트를 지우거나 `@Disabled`로 건너뛰어서 통과시키지 않는다.
- 공통 파일(`pom.xml`, `package.json`, `application.properties`, `SecurityConfig`, `DataSourceConfig`)은 BE1이나 FE1이 요청했을 때만 고친다.
- 의존성 추가, DB 스키마 변경, 엔티티 추가는 먼저 묻는다.
- 기능 동결(2일차 끝) 뒤에는 새 기능을 추가하지 않는다.
- `main`과 `develop`에 직접 push하거나, 다른 사람 브랜치에서 force push나 rebase를 하지 않는다.

## 10. 작업 끝낼 때

1. 바꾼 범위에 맞춰 검사를 돌린다(8절의 PR 전 검사).
2. 커밋 메시지와 PR 본문 초안을 8절 형식으로 만든다.
3. 다른 담당에게 넘길 것(메서드 모양, 응답 형식 등)이 생겼으면 마지막에 따로 알려준다.

## 11. 제출 전 점검 (2일차 오후)

- [ ] 다른 계정으로 로그인했을 때 남의 TIL이 API(403)와 RAG 검색(결과 없음) 둘 다에서 차단된다
- [ ] 글을 수정·삭제하면 예전 내용이 챗봇 답에 나오지 않는다
- [ ] 빈 질문·길이 초과가 400을 돌려주고 LLM을 부르지 않는다
- [ ] 저장소에 키·비밀번호가 없고 `.env.example`이 있다
- [ ] 다른 PC에서 `docker compose up -d` → `./mvnw spring-boot:run` → `npm run dev`로 실행된다
