# 4. API 설계서

[README](../README.md) · [강사 템플릿](https://github.com/inspirecamp7/Project_Guide/blob/main/0.%EA%B0%9C%EB%B0%9C%EC%82%B0%EC%B6%9C%EB%AC%BC%EB%AC%B8%EC%84%9C%ED%85%9C%ED%94%8C%EB%A6%BF/4.%20API%EC%84%A4%EA%B3%84%EC%84%9C.md) · **설계 초안** · B 취합, A·C·D·E·F 검토

## 공통 계약

기준 주소는 `http://localhost:8080/api`입니다. 요청과 응답은 JSON이며 가입·로그인 외에는 `Authorization: Bearer {accessToken}`을 사용합니다. 토큰 수명은 첫날 합의합니다. 아래 경로는 기준 주소 뒤에 붙입니다.

```json
{"success":true,"data":{"id":7,"title":"스프링 읽기"}}
```

```json
{"success":false,"code":"INVALID_INPUT","message":"입력값을 확인해주세요","data":{"errors":{"question":"질문을 1~500자로 입력해 주세요."}}}
```

실패 응답은 `success`, `code`, `message`를 항상 주고, 칸별 문구가 있으면 `data.errors.{칸 이름}`에 담습니다(400 입력 오류, 409 중복). 스택 트레이스와 SQL은 넣지 않습니다.

| 상태 | 화면 처리 |
| --- | --- |
| 200 / 201 / 204 | 조회·변경 성공 / 신규 생성 / 삭제 성공(본문 없음) |
| 400 / 401 / 403 | 입력 오류 표시 / 로그인으로 이동 / 권한 안내 |
| 404 / 409 | 대상 없음 / 중복 가입이나 삭제 불가 안내 |
| 429 / 503 | 요청 제한·외부 서비스 오류 시 재시도 안내 |

## 인증과 업무

| 담당 | 메서드와 경로 | 요청 | 성공 시 data 또는 상태 |
| --- | --- | --- | --- |
| A | POST `/auth/signup` | username, email, nickname, password, passwordConfirm(선택) | 201 · id, username, nickname. 중복은 409 `DUPLICATE_USERNAME`·`DUPLICATE_EMAIL` ·`DUPLICATE_NICKNAME`(닉네임 대소문자 무시) |
| A | POST `/auth/check-username` · `/auth/check-email` · `/auth/check-nickname` | 각각 `{username}` · `{email}` · `{nickname}` (로그인 불필요) | available(`true`면 사용 가능). 가입과 같은 규칙으로 다듬어(공백 제거, 아이디·이메일 소문자, 닉네임 대소문자 무시) 비교. 규칙 위반은 400 `INVALID_INPUT`. 확인 뒤에도 가입 때 다시 검사함 |
| A | POST `/auth/login` | username, password | accessToken, tokenType(`Bearer`), expiresIn(초), nickname. 실패는 401 `LOGIN_FAILED` |
| A | POST `/auth/password-reset/request` | email (로그인 불필요) | maskedEmail, expiresInMinutes(30). 보안키 10자를 메일로 보냄(이전 보안키는 무효). 없으면 404 `ACCOUNT_NOT_FOUND`, 메일 실패 503 `MAIL_UNAVAILABLE` |
| A | POST `/auth/password-reset/confirm` | resetKey, newPassword, newPasswordConfirm(선택) | 204. 보안키가 틀리거나 만료(30분)·사용됐으면 400 `INVALID_RESET_KEY`. 새 비밀번호 규칙은 가입과 같음 |
| A | POST `/auth/find-id` | email (로그인 불필요) | maskedUsername(예: `st*****23`), maskedEmail(예: `s***@example.com`). 없으면 404 `ACCOUNT_NOT_FOUND` |
| A | POST `/auth/logout` | 본문 없음, 토큰 필요 | 204. 서버는 기록만 남기고, 화면이 토큰을 지우면 로그아웃이 끝남 |
| A | GET `/members/me` | 토큰 필요 | id, username, email, nickname |
| A | GET `/chat/rooms?page=0&size=20` | 토큰 필요. size 1~100 | 내 채팅 목록(사이드). content는 `[{id, title, lastMessageAt}]`, 최근에 대화한 방부터. title은 첫 질문 앞 30자 |
| A | GET `/chat/messages?roomId=1&page=0&size=50` | 토큰 필요. roomId 필수, size 1~100 | 그 대화방의 기록. 남의 방·없는 방은 404 `CHAT_ROOM_NOT_FOUND`. content는 말풍선 배열 `[{id, role(USER·ASSISTANT), content, sources, toolName, createdAt}]`, page·size·totalElements·totalPages·first·last. page 0이 가장 최근이고, 한 페이지 안은 오래된 것부터 |
| A | GET `/categories` | 토큰 필요 | 과목 배열 `[{id, name}]`, 정해 둔 순서(Java, Spring, DB, Frontend, AI). 페이징 없음 |
| B | GET `/studies?page=0&size=10&sort=createdAt,desc` | 페이지는 0부터 | content, number, size, totalPages, totalElements |
| B | POST `/studies` | title | 201 · id, title |
| B | GET `/studies/{id}` | 경로의 스터디 번호 | id, title, joined, isOwner |
| B | PATCH `/studies/{id}` | 운영자만 title 수정 | id, title |
| B | DELETE `/studies/{id}` | 운영자만, [삭제 조건](database.md) 적용 | 204 |
| B | POST `/studies/{id}/memberships` | 본인 참여, 본문 없음 | 201 · joined, 중복은 409 |
| C | POST `/studies/{id}/meetings` | 운영자만 startsAt, ISO 8601 시차 포함 | 201 · id, startsAt |
| C | GET `/studies/{id}/meetings` | 참여자만 | 회차별 id, startsAt, attended 배열 |
| C | PUT `/meetings/{id}/attendance/me` | 참여자 본인, 본문 없음 | meetingId, attended, markedAt. 재요청 시 기존 값 유지 |

목록 예시

```json
{"success":true,"data":{"content":[{"id":7,"title":"스프링 읽기","joined":true}],"number":0,"size":10,"totalPages":1,"totalElements":1}}
```

## 챗봇

화면은 `POST /chat`(전체 경로 `/api/chat`)으로 질문합니다. Spring이 JWT로 회원을 확인한 뒤 아래 내부 API로 AI 서비스를 부르고, 받은 답을 공통 응답 형식에 담아 돌려줍니다. 아래는 실제 호출 전 화면 개발에 사용할 예시입니다.

```json
{"question":"내가 N+1 해결법을 뭐라고 정리했지?","roomId":null}
```

```json
{"success":true,"data":{"roomId":1,"answer":"12/03 TIL에 ...","sources":[{"postId":42,"title":"JPA 연관관계와 N+1","studyDate":"2026-12-03"}],"toolName":null}}
```

`roomId`를 비우면(새 채팅) 질문이 성공할 때 대화방을 새로 만들고 그 번호를 돌려줍니다. 같은 대화방에 이어서 물을 때는 받은 `roomId`를 보냅니다. 남의 방·없는 방이면 AI를 부르지 않고 404 `CHAT_ROOM_NOT_FOUND`입니다. 이어서 물을 때 Spring은 그 방의 지난 질문·답을 `history`로 함께 보내 AI가 앞 대화를 기억하고 답합니다(아래 내부 API 참고).

`data`에는 `toolName`도 있습니다. 답에 Tool을 썼으면 화면 태그 이름(`내 TIL 목록 조회`, `과목별 TIL 개수`), 안 썼으면 `null`입니다. Spring은 AI 답을 받은 뒤 질문과 답을 그 대화방(`chat_room`)의 `chat_message`에 저장하고, AI 호출이 실패하면 아무것도 저장하지 않습니다(새 채팅이면 대화방도 만들지 않음).

공백 또는 500자 초과는 Spring이 AI 서비스를 부르기 전에 400 `INVALID_INPUT`으로 처리합니다. Tool로만 답한 경우 `sources`가 빈 배열이어도 정상입니다. 브라우저는 회원 번호를 보내지 않습니다. OpenAI 호출은 AI 서비스만 수행합니다. [질문별 기대 동작](ai.md)을 함께 확인하세요.

## 내부 API (Spring → AI 서비스)

- 기준 주소는 `AI_SERVICE_URL`(비우면 `http://localhost:8000`)입니다. 이 주소는 외부에 공개하지 않습니다.
- Spring은 모든 `/internal/**` 요청에 `X-Internal-Token: {AI_INTERNAL_TOKEN}` 헤더를 붙입니다. 헤더가 없거나 값이 틀리면 AI 서비스는 401 `INTERNAL_UNAUTHORIZED`를 돌려줍니다. AI 서비스에 `AI_INTERNAL_TOKEN`이 비어 있으면 AI 서비스는 모든 내부 요청을 거절합니다.
- JSON 필드 이름은 camelCase입니다. 오류 응답은 `{"code": "...", "message": "..."}`입니다. AI 서비스는 FastAPI 기본 검증 오류(422)를 400 `VALIDATION_FAILED`로 바꿔서 돌려줍니다.

| 메서드 | 경로 | 요청 | 성공 | Spring이 부르는 때 | 타임아웃 |
| --- | --- | --- | --- | --- | --- |
| POST | `/internal/chat` | memberId, question, history | 200 answer, sources, route | `/api/chat` 요청마다 | 30초 |
| POST | `/internal/index` | postId, memberId, title, category, studyDate, content | 204 | TIL 작성·수정 커밋 뒤 | 10초 |
| DELETE | `/internal/index/{postId}` | 없음 | 204 (없는 글도 204) | TIL 삭제 커밋 뒤 | 10초 |
| GET | `/health` | 없음, 토큰 불필요 | 200 `{"status":"ok"}` | 기동 확인 | 2초 |

### POST /internal/chat

```json
{
  "memberId": 7,
  "question": "그럼 fetch join이랑 batch size 중 뭐가 나아?",
  "history": [
    { "role": "user", "content": "내가 N+1 해결법을 뭐라고 정리했지?" },
    { "role": "assistant", "content": "12/03 TIL에 Fetch Join과 default_batch_fetch_size를 정리했어요." }
  ]
}
```

- `history`는 같은 채팅방의 지난 질문·답입니다(오래된 것부터). `role`은 `user`(질문)·`assistant`(튜터 답)이고, 항상 `user`로 시작합니다. 새 채팅이면 빈 배열입니다.
- Spring은 최근 20줄(질문·답 10번)까지만 보내고, 내용이 모두 합쳐 6,000자를 넘으면 오래된 질문·답부터 뺍니다. 이번 질문(`question`)은 `history`에 넣지 않습니다.
- AI 서비스는 `history`를 앞 대화로 넣어 답합니다. 앞 대화는 답의 흐름을 잇는 데만 쓰고, 출처(`sources`)는 이번 검색 결과로만 만듭니다.

```json
{
  "answer": "12/03 TIL에 ...",
  "sources": [{ "postId": 42, "title": "JPA 연관관계와 N+1", "studyDate": "2026-12-03" }],
  "route": ["rag"]
}
```

- `sources`는 답의 근거가 된 글 목록이고, 같은 postId는 한 번만 들어갑니다. Tool로만 답했으면 빈 배열입니다.
- `route`는 이 질문에 쓰인 경로(`rag`, `tool:my_recent_tils` 등)입니다. Spring은 `route`를 로그에만 남기고 `/api/chat` 응답에는 넣지 않습니다.

### POST /internal/index

```json
{ "postId": 42, "memberId": 7, "title": "JPA 연관관계와 N+1",
  "category": "DB", "studyDate": "2026-12-03", "content": "## 문제\n..." }
```

| 필드 | 타입 | 규칙 |
| --- | --- | --- |
| postId | 정수 | 필수 |
| memberId | 정수 | 필수, 글 작성자 |
| title | 문자열 | 1~100자 |
| category | 문자열 | 필수, 과목 이름(예: `DB`) |
| studyDate | 문자열 | 필수, `YYYY-MM-DD` |
| content | 문자열 | 1~20,000자, 마크다운 |

같은 postId로 다시 부르면 AI 서비스는 예전 조각을 지우고 새로 색인합니다. 그래서 Spring은 수정과 재시도에 같은 API를 씁니다.

### DELETE /internal/index/{postId}

AI 서비스는 그 글의 조각을 모두 지웁니다. 조각이 없어도 204를 돌려주므로, Spring이 같은 요청을 다시 보내도 결과가 같습니다.

### 오류 코드

아래 표의 "화면이 받는 응답" 열은 `/internal/chat`에만 적용합니다.

| 상태 | code | 언제 | 화면이 받는 응답 |
| --- | --- | --- | --- |
| 400 | `VALIDATION_FAILED` | 필드 누락·형식 오류 | 400 `INVALID_INPUT` |
| 400 | `QUESTION_TOO_LONG` | 질문 500자 초과 | 400 `INVALID_INPUT` (Spring이 먼저 막으므로 보통은 오지 않음) |
| 401 | `INTERNAL_UNAUTHORIZED` | 내부 토큰 누락·불일치 | 503 `AI_UNAVAILABLE` (Spring은 설정 오류로 로그를 남김) |
| 404 | `NOT_FOUND` | 없는 경로 | 503 `AI_UNAVAILABLE` (Spring은 호출 경로 오류로 로그를 남김) |
| 405 | `METHOD_NOT_ALLOWED` | 경로는 있지만 허용하지 않는 메서드 | 503 `AI_UNAVAILABLE` (Spring은 호출 메서드 오류로 로그를 남김) |
| 429 | `AI_RATE_LIMITED` | OpenAI 호출 한도 | 429 `AI_RATE_LIMITED` |
| 503 | `AI_UNAVAILABLE` | OpenAI·DB 오류, AI 서비스가 처리하지 못한 예외 | 503 `AI_UNAVAILABLE` |

- `/api/chat`에서 AI 서비스에 연결하지 못하거나 타임아웃이 나면 Spring은 503 `AI_UNAVAILABLE`을 돌려줍니다.
- 색인·색인 삭제 호출이 실패하면 Spring은 오류를 로그에만 남깁니다. 글 저장을 되돌리지 않고, TIL API는 원래 성공 응답을 돌려줍니다.

### 색인 상태 (`indexed_at`)

- Spring은 TIL을 작성·수정하는 트랜잭션에서 `indexed_at`을 비웁니다. 커밋 뒤 색인 API가 204를 돌려주면 Spring이 `indexed_at`을 채웁니다.
- Spring은 기동할 때 `indexed_at`이 빈 글을 색인 API로 다시 보냅니다.
