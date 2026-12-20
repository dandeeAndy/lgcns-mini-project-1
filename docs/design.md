# 2. 시스템 아키텍처 설계서

[README](../README.md) · [강사 템플릿](https://github.com/inspirecamp7/Project_Guide/blob/main/0.%EA%B0%9C%EB%B0%9C%EC%82%B0%EC%B6%9C%EB%AC%BC%EB%AC%B8%EC%84%9C%ED%85%9C%ED%94%8C%EB%A6%BF/2.%EC%8B%9C%EC%8A%A4%ED%85%9C%EC%95%84%ED%82%A4%ED%85%8D%EC%B3%90%EC%84%A4%EA%B3%84%EC%84%9C.md) · **설계 초안** · A · D

## 구성도

AI 기능(Chat·RAG·Tool)은 Python(FastAPI) 서비스 `ai/`가 맡습니다. 화면은 Spring Boot만 부르고, Spring Boot가 내부 API로 AI 서비스를 부릅니다.

```mermaid
flowchart LR
    FE["Next.js · 3000"] -->|"/api/**, JWT"| BE["Spring Boot · 8080"]
    BE -->|"/internal/**, X-Internal-Token"| AI["AI 서비스 FastAPI · 8000"]
    BE -->|JPA| M[("MariaDB · 3306")]
    AI -->|읽기 전용 계정| M
    AI --> P[("PGvector · 5432")]
    AI -->|채팅·임베딩| O["OpenAI"]
```

| 서버 | 맡는 일 | 맡지 않는 일 |
| --- | --- | --- |
| Spring Boot | 인증(JWT), 회원·과목·TIL CRUD, 대화 기록 저장, AI 서비스 호출 | LLM 호출, 벡터 검색 |
| AI 서비스 | 질문 처리(Chat·RAG·Tool), TIL 색인·색인 삭제 | 사용자 인증(JWT), MariaDB 쓰기 |
| MariaDB | 회원·과목·TIL·대화 기록 | - |
| PGvector | TIL 조각과 임베딩 | - |

## 선택한 구성과 이유

- **화면**은 Next.js App Router를 제안합니다. 인증 상태와 API 호출을 공유하고, 브라우저는 Spring Boot에만 업무 요청을 보냅니다.
- **서버**는 Java 17, Spring Boot 4.0.x, Security 7.x, JPA, Validation, jjwt 0.12.7 기반입니다. Spring Boot는 MariaDB만 연결하고, AI 기능이 필요하면 JWT로 확인한 회원 ID를 붙여 AI 서비스의 [내부 API](api.md)를 부릅니다.
- **AI 서비스**는 Python 3.12, FastAPI, LangChain(`langchain-openai`, `langchain-postgres`, `langchain-text-splitters`)으로 만듭니다. PGvector와 OpenAI는 AI 서비스만 다룹니다. Tool이 MariaDB를 조회할 때는 SELECT 권한만 있는 계정을 씁니다.
- **저장소**는 변경이 잦은 회원·출석 데이터와 검색용 규칙 문서를 분리합니다. 출석을 다시 입력해도 문서를 재적재할 필요가 없습니다.

## 요청별 데이터 흐름

| 상황 | 처리 순서 | 경계와 확인 방법 |
| --- | --- | --- |
| 출석 등록 | 상세 화면 → JWT 확인 → 참여 관계 조회 → 출석 저장 → 화면 갱신 | 회원 ID는 서버에서 결정, 같은 회차는 한 번만 기록 |
| TIL 색인 (저장·수정) | TIL 저장·수정 커밋 → Spring → AI `POST /internal/index` → 분할(조각마다 `[제목 / 날짜]`) → 임베딩 → PGvector에서 같은 postId의 예전 조각을 지우고 새 조각 저장 → 204를 받으면 Spring이 `indexed_at` 기록 | 색인이 실패해도 글 저장은 되돌리지 않고 `indexed_at`을 비워 둠. Spring이 기동할 때 다시 색인 |
| 색인 삭제 | TIL 삭제 커밋 → Spring → AI `DELETE /internal/index/{postId}` → PGvector에서 그 글의 조각 삭제 | 조각이 없어도 204라서 다시 불러도 결과가 같음 |
| 내용 질문 (RAG) | 챗봇 → Spring `POST /api/chat`(JWT 확인) → AI `POST /internal/chat`(memberId, question, history) → ChatOpenAI가 검색 Tool `search_my_tils`를 부름(AI 서비스가 `member_id` 필터를 묶음, 필요하면 검색어를 바꿔 다시 찾음) → 답변, AI 서비스가 검색 결과로 출처를 붙임 → Spring이 대화 기록 저장 | 다시 찾아도 근거가 없으면 기록이 없다고 응답. 검색할지와 몇 번 찾을지는 모델이 정하고, 반복 상한은 AI 서비스가 정함 |
| 기록 질문 (Tool) | 챗봇 → Spring `POST /api/chat` → AI `POST /internal/chat` → `@tool` → MariaDB 읽기 전용 조회 → 답변 → Spring이 대화 기록 저장 | AI 서비스는 요청마다 memberId를 그래프 실행 문맥으로 Tool에 넘기고, LLM이 채우는 Tool 인자에는 memberId를 넣지 않음 |

## 접근 정책

가입·로그인 외 업무 API는 인증을 요구합니다. CORS 허용 Origin은 로컬 화면 `http://localhost:3000`으로 한정합니다. 브라우저에 모델 키나 DB 접속 정보를 전달하지 않습니다. 벡터 검색과 조회 도구는 로그인한 회원의 데이터만 다루고, 모델에는 답에 필요한 값만 전달합니다. 오류에는 내부 예외나 토큰을 포함하지 않습니다.

AI 서비스에는 아래 규칙을 추가로 적용합니다.

1. AI 서비스 포트(8000)는 외부에 열지 않습니다. 화면은 AI 서비스를 직접 부르지 않습니다.
2. AI 서비스는 `X-Internal-Token`이 맞는 `/internal/**` 요청만 처리합니다.
3. Spring은 JWT로 확인한 memberId만 AI 서비스에 보냅니다. AI 서비스는 memberId를 내부 API 요청에서만 읽습니다.
4. AI 서비스의 MariaDB 계정은 SELECT 권한만 가집니다.
5. `OPENAI_API_KEY`는 AI 서비스 환경변수에만 둡니다.
