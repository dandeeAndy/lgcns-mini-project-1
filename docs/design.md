# 2. 시스템 아키텍처 설계서

[README](../README.md) · 12/20 `develop` 기준(#44까지) · BE1 · AI · 제출용 정리본은 [2.시스템아키텍쳐설계서](../%EC%82%B0%EC%B6%9C%EB%AC%BC/2.%EC%8B%9C%EC%8A%A4%ED%85%9C%EC%95%84%ED%82%A4%ED%85%8D%EC%B3%90%EC%84%A4%EA%B3%84%EC%84%9C.md)

## 구성도

AI 기능(Chat·RAG·Tool)은 Python(FastAPI) 서비스 `ai/`가 맡습니다. 브라우저는 Next.js 서버만 부르고, Next.js가 Spring Boot에, Spring Boot가 내부 API로 AI 서비스에 요청을 넘깁니다.

```mermaid
flowchart LR
    B["브라우저"] -->|"/api/**, 세션 쿠키"| FE["Next.js · 3000"]
    FE -->|"/api/**, Bearer JWT"| BE["Spring Boot · 8080"]
    BE -->|"/internal/**, X-Internal-Token"| AI["AI 서비스 FastAPI · 8000"]
    BE -->|JPA| M[("MariaDB · 3306")]
    BE -->|SMTP| MP["Mailpit · 1025 / 8025"]
    AI -->|읽기 전용 계정| M
    AI --> P[("PGvector · 5432")]
    AI -->|채팅·임베딩| O["OpenAI"]
```

| 서버 | 맡는 일 | 맡지 않는 일 |
| --- | --- | --- |
| Next.js | 화면, 로그인 토큰을 HttpOnly 쿠키에 보관, `/api/**` 요청을 Spring으로 전달 | 업무 규칙, 권한 판단 |
| Spring Boot | 인증(JWT), 회원·과목·TIL CRUD, 대화방·대화 기록 저장, AI 서비스 호출 | LLM 호출, 벡터 검색 |
| AI 서비스 | 질문 처리(Chat·RAG·Tool), TIL 색인·색인 삭제 | 사용자 인증(JWT), MariaDB 쓰기 |
| MariaDB | 회원·과목·TIL·대화방·대화 기록·비밀번호 재설정 보안키 | - |
| PGvector | TIL 조각과 임베딩 | - |
| Mailpit | 비밀번호 재설정 메일을 받는 로컬 가짜 메일함 | - |

## 기술 스택

| 영역 | 기술 |
| --- | --- |
| Frontend | Next.js 16 (App Router), React 19, TypeScript, `react-markdown` |
| Backend | Java 17, Spring Boot 4.0.10, Maven, Spring Security + JWT(jjwt 0.12.7, BCrypt), Spring Data JPA, Validation, Spring Mail |
| AI | Python 3.12, FastAPI, `langchain-openai`(ChatOpenAI), `langchain`(`create_agent`, Tool 반복은 LangGraph가 돌림), `langchain-postgres`(PGVectorStore), `langchain-text-splitters`, 의존성은 `uv` |
| LLM · 임베딩 | OpenAI `gpt-4o-mini`, `text-embedding-3-small`(1536차원) |
| DB | MariaDB 11.4 (Spring이 쓰고 AI 서비스는 읽기 전용 계정으로 조회), PGvector `pgvector/pgvector:0.8.7-pg17` (AI 서비스만 씀) |
| 실행 | Docker Compose(MariaDB, Mailpit, PGvector, AI 서비스) + `./mvnw spring-boot:run` + `npm run dev` |

## 선택한 구성과 이유

- **AI를 Python 서비스로 나눴습니다.** LangChain 생태계(PGVectorStore, Tool 호출)를 그대로 쓰고, AI 담당이 Spring 공통 파일을 건드리지 않고 독립적으로 배포·테스트할 수 있습니다. Spring Boot는 MariaDB DataSource 하나만 연결하고, PGvector와 OpenAI 키는 AI 서비스만 다룹니다.
- **로그인 토큰은 Next.js 서버가 HttpOnly 쿠키로 보관합니다.** 브라우저 스크립트가 토큰을 읽을 수 없고, Next.js 서버가 요청마다 `Authorization: Bearer`를 붙여 Spring에 전달합니다.
- **색인은 이벤트로 연결합니다.** TIL 서비스는 "저장됐다·삭제됐다" 이벤트만 발행하고, 커밋 뒤에 리스너가 AI 서비스를 부릅니다. 롤백된 글은 색인하지 않고, AI를 기다리는 동안 DB 트랜잭션을 잡지 않습니다.
- **답은 SSE로 나눠 보냅니다.** 검색과 답 생성이 오래 걸려도 화면이 진행 상황(`progress`)과 답의 앞부분(`delta`)을 먼저 받습니다.

## 요청별 데이터 흐름

| 상황 | 처리 순서 | 경계와 확인 방법 |
| --- | --- | --- |
| 로그인 | 화면 → Next.js `/api/auth/login` → Spring이 아이디·비밀번호 확인 후 JWT 발급 → Next.js가 토큰을 HttpOnly 쿠키에 저장 | 실패하면 칸을 알려 주지 않고 401 `LOGIN_FAILED` 하나만 |
| TIL 조회·작성 | 화면 → Next.js(쿠키의 JWT를 헤더로) → Spring이 JWT에서 회원 번호를 꺼냄 → 내 글만 조회·저장 | 남의 글은 403, 회원 번호는 요청 값으로 받지 않음 |
| TIL 색인 (저장·수정) | TIL 저장·수정 커밋 → Spring → AI `POST /internal/index` → 분할(조각마다 `[제목 / 날짜]`) → 임베딩 → PGvector에서 같은 postId의 예전 조각을 지우고 새 조각 저장 → 204를 받으면 Spring이 `indexed_at` 기록 | 색인이 실패해도 글 저장은 되돌리지 않고 `indexed_at`을 비워 둠. Spring이 기동할 때 다시 색인 |
| 색인 삭제 | TIL 삭제 커밋 → Spring → AI `DELETE /internal/index/{postId}` → PGvector에서 그 글의 조각 삭제 | 조각이 없어도 204라서 다시 불러도 결과가 같음 |
| 내용 질문 (RAG) | 챗봇 → Spring `POST /api/chat`(JWT 확인) → AI `POST /internal/chat`(memberId, question, history) → 튜터 그래프에서 모델이 검색 Tool `search_my_tils`를 부름(Tool이 실행 문맥의 회원 번호로 `member_id` 필터를 검, 필요하면 검색어를 바꿔 다시 찾음) → 답변, AI 서비스가 검색 결과로 출처를 붙임 → Spring이 대화 기록 저장 | 다시 찾아도 근거가 없으면 기록이 없다고 응답. 검색할지와 몇 번 찾을지는 모델이 정하고, 반복 상한은 AI 서비스가 정함 |
| 기록 질문 (Tool) | 챗봇 → Spring `POST /api/chat` → AI `POST /internal/chat` → `@tool` → MariaDB 읽기 전용 조회 → 답변 → Spring이 대화 기록 저장 | AI 서비스는 요청마다 memberId를 그래프 실행 문맥으로 Tool에 넘기고, LLM이 채우는 Tool 인자에는 memberId를 넣지 않음 |
| 비밀번호 재설정 | 화면 → Spring `POST /api/auth/password-reset/request` → 보안키 해시 저장 → 메일 발송 → `confirm`으로 새 비밀번호 저장 | 보안키는 30분, 한 번만 쓸 수 있음 |
| 회원 탈퇴 | 마이페이지 → Spring `POST /api/members/me/withdraw`(비밀번호 확인) → 한 트랜잭션에서 대화 → 대화방 → 보안키 → TIL → 회원 순서로 삭제 → 커밋 뒤 글마다 AI `DELETE /internal/index/{postId}` → Next.js가 쿠키 삭제 | 비밀번호가 틀리면 400이고 아무것도 지우지 않음. 색인 삭제가 실패해도 탈퇴는 유지 (#33·#43) |

RAG 검색 Tool(`search_my_tils`), 기록 조회 Tool 2개, 색인 API(#20·#28)와 Spring 색인 리스너(#26·#29)는 모두 `develop`에 들어왔습니다. 튜터의 질문 처리는 #44부터 LangChain `create_agent`가 만든 LangGraph 그래프가 돌립니다.

## 접근 정책

가입·로그인·아이디 찾기·비밀번호 재설정 외 업무 API는 인증을 요구합니다. CORS 허용 Origin은 `CORS_ALLOWED_ORIGINS`(기본 `http://localhost:3000`)로 한정합니다. 브라우저에 모델 키나 DB 접속 정보를 전달하지 않습니다. 벡터 검색과 조회 Tool은 로그인한 회원의 데이터만 다루고, 모델에는 답에 필요한 값만 전달합니다. 오류에는 내부 예외, SQL, 토큰을 포함하지 않습니다.

AI 서비스에는 아래 규칙을 추가로 적용합니다.

1. AI 서비스 포트(8000)와 PGvector 포트는 `127.0.0.1`에만 엽니다. 화면은 AI 서비스를 직접 부르지 않습니다.
2. AI 서비스는 `X-Internal-Token`이 맞는 `/internal/**` 요청만 처리합니다. 토큰이 없거나 틀리면 401입니다.
3. Spring은 JWT로 확인한 memberId만 AI 서비스에 보냅니다. AI 서비스는 memberId를 내부 API 요청에서만 읽습니다.
4. AI 서비스의 MariaDB 계정은 SELECT 권한만 가집니다.
5. `OPENAI_API_KEY`는 AI 서비스 환경변수에만 둡니다.
