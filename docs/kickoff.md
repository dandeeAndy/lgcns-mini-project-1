# 1. 프로젝트 계획서

[README](../README.md) · [기획서](%E1%84%80%E1%85%B5%E1%84%92%E1%85%AC%E1%86%A8%E1%84%89%E1%85%A5.md) · 12/17 `develop` 기준 · 전원 작성, 팀장 취합 · 제출용 정리본은 [1.프로젝트계획서](../%EC%82%B0%EC%B6%9C%EB%AC%BC/1.%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8%EA%B3%84%ED%9A%8D%EC%84%9C.md)

## 목적

**TIL 학습 도우미**는 내가 쓴 TIL(Today I Learned)을 근거로, 내가 쓴 표현 그대로 학습 내용을 다시 설명해 주는 학습 튜터입니다.

| 문제 | 해결 |
| --- | --- |
| TIL이 쌓이기만 하고 필요할 때 어느 글에 있었는지 찾기 어렵다 | 비공개 TIL 게시판에 과목·학습 날짜와 함께 마크다운으로 쓰고, 과목 필터·제목 검색으로 찾는다 |
| 막히면 남이 쓴 설명으로 처음부터 다시 이해해야 한다 | 튜터가 **내 글 조각만** 검색해(RAG) 내 표현으로 답하고, 근거 글의 제목·날짜를 출처로 붙인다 |
| 이번 주에 무엇을 공부했는지 한눈에 보이지 않는다 | 기록 조회 Tool이 기간·과목별 내 글을 조회해 개수와 목록으로 답한다 |

바꾸지 않는 결정은 세 가지입니다.

1. **TIL은 작성자만 봅니다.** 공유·댓글이 없는 개인 게시판이고, 모든 조회는 로그인 사용자 기준입니다.
2. **튜터는 내 글만 검색합니다.** 검색마다 `member_id` 필터를 걸고 답에 근거 글의 제목과 날짜를 붙입니다.
3. **웹 검색은 하지 않습니다.** TIL에 없는 내용은 "TIL에 관련 기록이 없어요"라고 답합니다.

## 팀 구성

LG CNS AM Inspire Camp 7기 4조, 5명입니다. 팀장은 다섯 명 가운데 한 명이 겸하며 PR 병합과 통합 테스트를 맡습니다. 각자 맡은 파일만 고치고, 공통 파일(`pom.xml`, `application.properties`, `SecurityConfig`, `docker-compose.yml`)은 BE1이, `package.json`은 FE1이 관리합니다.

| 역할 | GitHub | 끝까지 구현하는 기능 | 주로 고치는 곳 |
| --- | --- | --- | --- |
| BE1 · 공통 기반 | [@Lemon0610](https://github.com/Lemon0610) | 회원가입·로그인(JWT, BCrypt), 아이디·비밀번호 찾기, 마이페이지, CORS, 공통 오류 응답, 과목, 대화방·대화 기록, `POST /api/chat` 중계, AI 클라이언트 | `config/`, `security/`, `exception/`, `member/`, `category/`, `chat/`, `aiclient/`, `docker-compose.yml` |
| BE2 · TIL 글 | [@lsM1N00](https://github.com/lsM1N00) | TIL 작성·수정·삭제·상세·목록, 과목 필터·제목 검색·페이징, 작성자 확인, 커밋 뒤 색인 요청과 기동 재색인 | `til/` |
| AI | [@Jooman-Lee](https://github.com/Jooman-Lee) | Python AI 서비스: 내부 API(질문·색인·색인 삭제), RAG, Tool, 시스템 프롬프트, 평가 질문 | `ai/` |
| FE1 | [@dandeeAndy](https://github.com/dandeeAndy) | Next.js 프로젝트, API 클라이언트와 로그인 상태, 로그인·회원가입·아이디/비밀번호 찾기·학습 튜터 화면 | `app/login`, `app/signup`, `app/chat`, `components/auth`, `components/chat`, `lib/api` |
| FE2 | [@yuvin00](https://github.com/yuvin00) | 공통 컴포넌트, TIL 목록·상세·작성·수정 화면, 마크다운 보기 | `app/tils/**`, `components/til`, `components/common` |

### 담당 사이에 넘겨준 것

| 받는 사람 | 넘긴 것 | 정리된 곳 |
| --- | --- | --- |
| AI → BE1·BE2 | 내부 API 계약(질문·색인·색인 삭제, `X-Internal-Token`) | [API 설계서 내부 API 절](api.md#내부-api-spring--ai-서비스) |
| BE1 → 전원 | 바로 실행되는 프로젝트, 로그인 API, MariaDB 연결 | [README 실행 준비](../README.md#실행-준비) |
| BE1 → BE2 | `AiClient.index()`·`deleteIndex()` 메서드 모양 | [Backend 명세서](backend.md#ai-서비스-호출) |
| BE2 → FE2 | TIL 작성·수정·삭제·상세·목록 API | [API 설계서 TIL 절](api.md#til-글-tils) |
| BE1·BE2 → AI | Tool이 읽을 `til_post`·`category` 테이블과 컬럼 이름 | [데이터베이스 설계서](database.md) |
| AI·BE1 → FE1 | 챗 SSE 이벤트(`progress`, `delta`, `done`, `error`)와 오류 형식 | [API 설계서 챗봇 절](api.md#챗봇) |

## 일정

2026년 12월 15일(화)부터 21일(월)까지입니다. 2일차 끝에 기능을 동결하고, 그 뒤에는 버그 수정·튜닝·문서·발표 준비만 합니다.

| 날짜 | 목표 | 확인 내용 |
| --- | --- | --- |
| 12/15(화) | 기획과 계약 | API와 역할 합의, 색인 인터페이스 공유, MariaDB 연결과 로그인 확인 |
| 12/16(수) | 모듈 단독 동작 | 각자 맡은 API와 화면이 혼자 동작한다 |
| 12/17(목) | **최소 완성선**, 기능 동결 | 로그인 → 내 TIL 목록 → RAG "내가 정리한 N+1 해결법" → Tool "이번 주 쓴 TIL"이 화면에서 된다 |
| 12/18(금) | 검증과 튜닝 | 두 계정 데이터 격리, 글 수정·삭제 뒤 색인, 평가 질문 Before/After, 다른 PC 실행 확인 |
| 12/21(월) | 제출·발표 | `main` 배포, 산출물 7종·발표 자료 제출, 25분 발표 |

매일 15분 동안 완료한 일, 오늘 목표, 막힌 점을 공유하고 업무보고서에 남깁니다.

## 주요 기능

| 구분 | 기능 | 상태 (12/17) |
| --- | --- | --- |
| 회원 | 회원가입(아이디·이메일·닉네임 중복 확인), 로그인(JWT), 로그아웃, 아이디 찾기, 메일 보안키로 비밀번호 재설정, 마이페이지 닉네임 수정 | `develop`에 있음 |
| TIL | 작성·수정·삭제·상세, 목록(과목 필터, 제목 검색, 학습 날짜 최신순 10개 페이징), 작성자만 조회 | `develop`에 있음 |
| 색인 | 저장·수정·삭제가 커밋되면 AI 서비스에 색인·색인 삭제 요청, 실패한 글은 Spring 기동 때 재색인 | AI 색인 API는 `develop`에 있음(#20). Spring 쪽은 `feature/be2-til-index` PR |
| 학습 튜터 | 대화방 목록, 대화 기록 다시 보기, SSE로 진행 상황과 답을 나눠 받기, 출처 칩으로 원문 이동 | `develop`에 있음 |
| RAG | 내 글 조각만 검색(`member_id` 필터), 근거 글의 제목·날짜를 출처로, 근거가 없으면 "기록 없음" | `develop`에 있음 (#20) |
| Tool | 최근 N일 내 TIL 목록, 과목별 내 TIL 개수 | AI 4단계 예정 |

만들지 않는 기능은 웹 검색, 글 공유·댓글·좋아요, 소셜 로그인, 관리자 화면, 이미지 업로드입니다.

## 성공 기준

- [ ] 로그인 → 내 TIL 목록 → RAG 질문 1건 → Tool 질문 1건이 화면에서 동작한다.
- [ ] 다른 계정의 글은 목록·상세(403)·튜터 답 어디에도 나오지 않는다.
- [ ] 글을 수정·삭제하면 예전 내용이 튜터 답에 나오지 않는다.
- [ ] 빈 질문과 500자 초과 질문은 400이고 LLM을 부르지 않는다.
- [ ] 평가 질문(RAG 4, Tool 4, 둘 다 2, 범위 밖 3) 중 범위 안 10개에서 8개 이상 RAG와 Tool을 맞게 고른다.
- [ ] 다른 PC에서 `docker compose up -d --build` → `./mvnw spring-boot:run` → `npm run dev` 순서로 실행된다.
