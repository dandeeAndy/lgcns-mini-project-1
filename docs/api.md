# 4. API 설계서

[README](../README.md) · [강사 템플릿](https://github.com/inspirecamp7/Project_Guide/blob/main/0.%EA%B0%9C%EB%B0%9C%EC%82%B0%EC%B6%9C%EB%AC%BC%EB%AC%B8%EC%84%9C%ED%85%9C%ED%94%8C%EB%A6%BF/4.%20API%EC%84%A4%EA%B3%84%EC%84%9C.md) · 12/20 `develop` 기준(#44까지) · BE1·BE2 취합, AI·FE1·FE2 검토 · 제출용 정리본은 [4. API설계서](../%EC%82%B0%EC%B6%9C%EB%AC%BC/4.%20API%EC%84%A4%EA%B3%84%EC%84%9C.md)

## 공통 계약

기준 주소는 `http://localhost:8080/api`입니다. 요청과 응답은 JSON이며(`/api/chat`의 응답만 SSE), 가입·로그인·중복 확인 3개(아이디·이메일·닉네임)·아이디 찾기·비밀번호 재설정 외에는 `Authorization: Bearer {accessToken}`을 사용합니다. 토큰 수명은 60분(`JWT_EXPIRATION_MINUTES`)입니다. 화면은 Next.js 서버를 거쳐 부르고, Next.js가 HttpOnly 쿠키의 토큰을 헤더에 붙입니다. 아래 경로는 기준 주소 뒤에 붙입니다.

```json
{"success":true,"data":{"id":42,"title":"JPA 연관관계와 N+1"}}
```

```json
{"success":false,"code":"INVALID_INPUT","message":"입력값을 확인해주세요","data":{"errors":{"question":"질문을 1~500자로 입력해 주세요."}}}
```

실패 응답은 `success`, `code`, `message`를 항상 주고, 칸별 문구가 있으면 `data.errors.{칸 이름}`에 담습니다(400 입력 오류, 409 중복). 스택 트레이스와 SQL은 넣지 않습니다.

| 상태 | 화면 처리 |
| --- | --- |
| 200 / 201 / 204 | 조회·변경 성공 / 신규 생성 / 삭제·회원 탈퇴 성공(본문 없음) |
| 400 / 401 / 403 | 입력 오류 표시 / 로그인으로 이동 / 권한 안내 |
| 404 / 409 | 대상 없음 / 중복 가입이나 삭제 불가 안내 |
| 429 / 503 | 요청 제한·외부 서비스 오류 시 재시도 안내 |

회원 탈퇴의 비밀번호 불일치는 401이 아니라 400 `WRONG_PASSWORD`입니다. 401이면 화면이 로그인이 끝난 줄 알고 로그아웃시키기 때문입니다.

## 인증과 업무

| 담당 | 메서드와 경로 | 요청 | 성공 시 data 또는 상태 |
| --- | --- | --- | --- |
| BE1 | POST `/auth/signup` | username, email, nickname, password, passwordConfirm(선택) | 201 · id, username, nickname. 중복은 409 `DUPLICATE_USERNAME`·`DUPLICATE_EMAIL` ·`DUPLICATE_NICKNAME`(닉네임 대소문자 무시) |
| BE1 | POST `/auth/check-username` · `/auth/check-email` · `/auth/check-nickname` | 각각 `{username}` · `{email}` · `{nickname}` (로그인 불필요) | available(`true`면 사용 가능). 가입과 같은 규칙으로 다듬어(공백 제거, 아이디·이메일 소문자, 닉네임 대소문자 무시) 비교. 규칙 위반은 400 `INVALID_INPUT`. 확인 뒤에도 가입 때 다시 검사함 |
| BE1 | POST `/auth/login` | username, password | accessToken, tokenType(`Bearer`), expiresIn(초), nickname. 실패는 401 `LOGIN_FAILED` |
| BE1 | POST `/auth/password-reset/request` | email (로그인 불필요) | maskedEmail, expiresInMinutes(30). 보안키 10자를 메일로 보냄(이전 보안키는 무효). 없으면 404 `ACCOUNT_NOT_FOUND`, 메일 실패 503 `MAIL_UNAVAILABLE` |
| BE1 | POST `/auth/password-reset/confirm` | resetKey, newPassword, newPasswordConfirm(선택) | 204. 보안키가 틀리거나 만료(30분)·사용됐으면 400 `INVALID_RESET_KEY`. 새 비밀번호 규칙은 가입과 같음 |
| BE1 | POST `/auth/find-id` | email (로그인 불필요) | maskedUsername(예: `st*****23`), maskedEmail(예: `s***@example.com`). 없으면 404 `ACCOUNT_NOT_FOUND` |
| BE1 | POST `/auth/logout` | 본문 없음, 토큰 필요 | 204. 서버는 기록만 남기고, 화면이 토큰을 지우면 로그아웃이 끝남 |
| BE1 | GET `/members/me` | 토큰 필요 | id, username, email, nickname |
| BE1 | PATCH `/members/me/nickname` | `{nickname}`, 토큰 필요. 가입과 같은 규칙(앞뒤 공백 빼고 2~20자) | 바뀐 내 정보 id, username, email, nickname. 다른 회원이 쓰는 닉네임은 409 `DUPLICATE_NICKNAME`(대소문자 무시, 내 지금 닉네임은 중복 아님) |
| BE1 | POST `/members/me/withdraw` | `{password}`, 토큰 필요 | 204(본문 없음). 내 회원·TIL·대화방·대화 기록·비밀번호 재설정 보안키를 지우고, 커밋 뒤 글마다 AI 색인 삭제를 요청함. 비밀번호가 틀리면 400 `WRONG_PASSWORD` "비밀번호가 맞지 않습니다."(`data.errors.password`), 비우면 400 `INVALID_INPUT` "비밀번호를 입력해 주세요.", 토큰이 없거나 이미 탈퇴한 계정의 토큰이면 401. 비밀번호를 본문으로 받아야 해서 DELETE 대신 POST를 씀 |
| BE1 | GET `/chat/rooms?page=0&size=20` | 토큰 필요. size 1~100 | 내 채팅 목록(사이드). content는 `[{id, title, lastMessageAt}]`, 최근에 대화한 방부터. title은 첫 질문 앞 30자 |
| BE1 | GET `/chat/messages?roomId=1&page=0&size=50` | 토큰 필요. roomId 필수, size 1~100 | 그 대화방의 기록. 남의 방·없는 방은 404 `CHAT_ROOM_NOT_FOUND`. content는 말풍선 배열 `[{id, role(USER·ASSISTANT), content, sources, toolName, createdAt}]`, page·size·totalElements·totalPages·first·last. page 0이 가장 최근이고, 한 페이지 안은 오래된 것부터 |
| BE1 | GET `/categories` | 토큰 필요 | 과목 배열 `[{id, name}]`, 정해 둔 순서(Java, Spring, DB, Frontend, AI). 페이징 없음 |
| BE1 | POST `/chat` | question(1~500자, 공백만은 안 됨), roomId(선택, 새 채팅이면 생략) | 200 `text/event-stream`. 이벤트는 아래 [챗봇](#챗봇) 절. 스트림을 열기 전 오류는 공통 오류 JSON |
| BE2 | GET `/tils?categoryId=3&q=JPA&from=2026-12-01&to=2026-12-18&page=0` | 토큰 필요. categoryId·q는 선택, page는 0부터. `from`·`to`(선택, `YYYY-MM-DD`, 그날 포함)는 학습 날짜 범위. 둘 중 하나만 줘도 됨. `from`이 `to`보다 늦으면 400 `INVALID_INPUT`(`data.errors.to`), 날짜 형식이 틀리면 400 `INVALID_INPUT`. sort·size는 받지 않음 | 내 TIL 목록. 학습 날짜 최신순(같은 날짜는 나중에 쓴 글부터) 10개. content는 카드 배열 `[{id, categoryId, categoryName, title, preview, studyDate, indexed}]`, page·size·totalElements·totalPages·first·last |
| BE2 | GET `/tils/{id}` | 토큰 필요 | id, categoryId, categoryName, title, content, studyDate, indexed, createdAt, updatedAt. 남의 글은 403 `TIL_FORBIDDEN`, 없는 글은 404 `TIL_NOT_FOUND` |
| BE2 | POST `/tils` | title, content, categoryId, studyDate | 201 · 상세와 같은 형식. 없는 과목은 404 `CATEGORY_NOT_FOUND` |
| BE2 | PUT `/tils/{id}` | 작성과 같음(네 칸 모두 보냄) | 상세와 같은 형식. 남의 글은 403 `TIL_FORBIDDEN`, 없는 글·과목은 404 |
| BE2 | DELETE `/tils/{id}` | 토큰 필요, 본문 없음 | 204. 남의 글은 403 `TIL_FORBIDDEN`, 없는 글은 404 `TIL_NOT_FOUND` |

### TIL 글 (`/tils`)

작성·수정 요청

```json
{"title":"JPA 연관관계와 N+1","content":"## 문제\n목록을 조회하면 ...","categoryId":3,"studyDate":"2026-12-03"}
```

상세 응답 (작성 201, 상세·수정 200)

```json
{"success":true,"data":{"id":42,"categoryId":3,"categoryName":"DB","title":"JPA 연관관계와 N+1","content":"## 문제\n목록을 조회하면 ...","studyDate":"2026-12-03","indexed":false,"createdAt":"2026-12-03T21:00:00","updatedAt":null}}
```

목록 응답

```json
{"success":true,"data":{"content":[{"id":42,"categoryId":3,"categoryName":"DB","title":"JPA 연관관계와 N+1","preview":"## 문제 목록을 조회하면 ...","studyDate":"2026-12-03","indexed":false}],"page":0,"size":10,"totalElements":1,"totalPages":1,"first":true,"last":true}}
```

- 모든 TIL은 본인만 봅니다. Spring은 회원 번호를 토큰에서만 읽고, 브라우저는 회원 번호를 보내지 않습니다. 목록에는 내 글만 나옵니다.
- 입력 규칙을 어기면 400 `INVALID_INPUT`이고, 칸별 문구는 `data.errors.{칸 이름}`에 담깁니다.

| 칸 | 규칙 | 문구 |
| --- | --- | --- |
| title | 1~100자, 공백만은 안 됨 | 제목은 1자 이상 100자 이하로 입력하세요. |
| content | 1~20,000자, 마크다운 | 본문은 1자 이상 20,000자 이하로 입력하세요. |
| categoryId | 필수, `GET /categories`의 id | 과목을 선택하세요. |
| studyDate | 필수, `YYYY-MM-DD`, 오늘 이후 날짜는 안 됨 | 학습 날짜를 입력하세요. / 학습 날짜는 오늘 이전(오늘 포함)이어야 합니다. |

- 제목 검색(`q`)은 앞뒤 공백을 빼고, 대소문자를 무시하고 제목에 그 글자가 들어간 글을 찾습니다. `%`·`_`도 글자 그대로 찾습니다. `q`가 비어 있으면 검색하지 않습니다.
- 목록의 `categoryId`가 없는 과목이면 404가 아니라 빈 목록입니다.
- `preview`는 본문의 줄바꿈·연속 공백을 한 칸으로 줄인 앞 100자이고, 더 길면 끝에 `…`를 붙입니다. 마크다운 기호는 그대로 둡니다.
- `updatedAt`은 수정한 적 없는 글이면 `null`입니다.
- `indexed`는 챗봇 검색용 색인이 끝났는지(`indexed_at`이 있는지)입니다. 아래 [색인 상태](#색인-상태-indexed_at)를 참고하세요.

## 챗봇

화면은 `POST /chat`(전체 경로 `/api/chat`)으로 질문합니다. Spring이 JWT로 회원을 확인한 뒤 아래 내부 API로 AI 서비스를 부르고, AI 서비스가 보내는 이벤트를 SSE(`text/event-stream`)로 화면에 그대로 넘깁니다. 답이 오래 걸려도 화면은 진행 상황과 답의 앞부분을 먼저 받습니다. 아래는 실제 호출 전 화면 개발에 사용할 예시입니다.

```json
{"question":"내가 N+1 해결법을 뭐라고 정리했지?","roomId":null}
```

```text
event: progress
data: {"step":"generating","message":"답을 만드는 중…"}

event: delta
data: {"text":"12/03 TIL에 "}

event: delta
data: {"text":"정리한 해결법은 ..."}

event: done
data: {"roomId":1,"answer":"12/03 TIL에 정리한 해결법은 ...","sources":[{"postId":42,"title":"JPA 연관관계와 N+1","studyDate":"2026-12-03"}],"toolName":null}
```

- `roomId`를 비우면(새 채팅) 답이 끝나 저장될 때 대화방을 새로 만들고, `done`에 그 번호를 담아 줍니다. 같은 대화방에 이어서 물을 때는 받은 `roomId`를 보냅니다. 남의 방·없는 방이면 AI를 부르지 않고 404 `CHAT_ROOM_NOT_FOUND`(공통 응답 형식)입니다.
- 이어서 물으면 Spring은 그 방의 지난 질문·답을 `history`로 AI 서비스에 함께 보냅니다. AI는 지난 질문을 보고 이번 질문이 무엇을 가리키는지(예: "그거") 알아 답하고, 지난 튜터 답의 내용은 다시 쓰지 않고 TIL에서 새로 찾습니다(아래 내부 API 참고).
- 화면으로 가는 `done`은 AI의 `done`에 `roomId`와 `toolName`을 더한 것입니다. `toolName`은 지금 쓰지 않아 늘 `null`입니다.
- 채팅 목록은 `GET /chat/rooms`, 대화방 하나의 기록은 `GET /chat/messages?roomId=`로 불러옵니다(위 표). 기록을 불러오지 못해도 새 질문은 보낼 수 있습니다.

- 이벤트의 종류와 순서는 아래 [POST /internal/chat](#post-internalchat)과 같습니다. `progress`는 `delta` 사이에도 올 수 있으므로, 화면은 `progress`를 받아도 이미 받은 글을 지우지 않습니다.
- 스트림을 열기 전의 오류(입력 오류, 로그인 오류, AI 서비스 연결 실패)는 위 공통 응답 형식과 HTTP 상태로 돌려줍니다. 공백 또는 500자 초과는 Spring이 AI 서비스를 부르기 전에 400 `INVALID_INPUT`으로 처리합니다.
- 스트림을 연 뒤의 오류는 `error` 이벤트(`{"code":"AI_UNAVAILABLE","message":"..."}`)로 오고, 그 뒤 스트림이 닫힙니다. `code`는 `AI_RATE_LIMITED`(잠시 뒤 다시 시도 안내)와 `AI_UNAVAILABLE` 둘뿐입니다. `error` 앞에 온 `delta`는 답의 일부일 수 있습니다.
- `progress`와 `error`의 `message`는 화면에 그대로 보여 줄 문구입니다.

Spring이 지킬 것:

- `done`을 받으면 질문과 `done`의 `answer`·`sources`를 그 대화방의 대화 기록에 저장한 뒤(새 채팅이면 대화방도 이때 만듦) `roomId`를 더한 `done`을 화면에 넘깁니다. 저장에 실패하면 `done` 대신 `error`(`AI_UNAVAILABLE`)를 보냅니다. `progress`는 저장하지 않습니다.
- 브라우저가 `done` 전에 연결을 끊으면 Spring도 AI 서비스와의 연결을 끊고 대화 기록을 저장하지 않습니다. AI 서비스는 연결이 끊기면 OpenAI 호출을 바로 멈춥니다.
- AI 서비스가 30초 동안 아무것도 보내지 않거나, `done`·`error` 없이 스트림이 끝나면 화면에 `error`(`AI_UNAVAILABLE`)를 보냅니다.
- `/api/chat`의 전체 시간에는 제한을 두지 않습니다. 서버가 비동기 요청에 기본으로 거는 시간 제한도 이 경로에서는 끕니다.

화면이 지킬 것:

- 브라우저는 Next.js의 `/api/chat`에 POST 요청을 보내고 fetch로 SSE 응답을 읽습니다. Next.js 서버가 세션 쿠키의 JWT를 `Authorization: Bearer` 헤더에 붙여 Spring에 전달합니다.
- SSE 규격대로 읽습니다. 빈 줄로 이벤트를 나누고, `event:`·`data:` 뒤의 공백 하나는 있을 수도 없을 수도 있으며, `:`로 시작하는 줄은 무시합니다. 이벤트 하나가 여러 번에 나뉘어 도착할 수 있습니다.

기록 조회 Tool(`my_recent_tils`, `my_til_count_by_category`)로만 답한 경우 `sources`가 빈 배열이어도 정상입니다. 브라우저는 회원 번호를 보내지 않습니다. OpenAI 호출은 AI 서비스만 수행합니다. [질문별 기대 동작](ai.md)을 함께 확인하세요.

## 내부 API (Spring → AI 서비스)

- 기준 주소는 `AI_SERVICE_URL`(비우면 `http://localhost:8000`)입니다. 이 주소는 외부에 공개하지 않습니다.
- Spring은 모든 `/internal/**` 요청에 `X-Internal-Token: {AI_INTERNAL_TOKEN}` 헤더를 붙입니다. 헤더가 없거나 값이 틀리면 AI 서비스는 401 `INTERNAL_UNAUTHORIZED`를 돌려줍니다. AI 서비스에 `AI_INTERNAL_TOKEN`이 비어 있으면 AI 서비스는 모든 내부 요청을 거절합니다.
- 요청 본문이 있으면 `Content-Type: application/json` 헤더를 붙입니다. 헤더가 없거나 다른 형식이면 AI 서비스는 본문을 읽지 않고 400 `VALIDATION_FAILED`를 돌려줍니다.
- JSON 필드 이름은 camelCase입니다. 오류 응답은 `{"code": "...", "message": "..."}`입니다. AI 서비스는 FastAPI 기본 검증 오류(422)를 400 `VALIDATION_FAILED`로 바꿔서 돌려줍니다.

| 메서드 | 경로 | 요청 | 성공 | Spring이 부르는 때 | 타임아웃 |
| --- | --- | --- | --- | --- | --- |
| POST | `/internal/chat` | memberId, question, history | 200 SSE 스트림 (progress, delta, done) | `/api/chat` 요청마다 | 이벤트 사이 30초 |
| POST | `/internal/index` | postId, memberId, title, category, studyDate, content | 204 | TIL 작성·수정 커밋 뒤 | 10초 |
| DELETE | `/internal/index/{postId}` | 없음 | 204 (없는 글도 204) | TIL 삭제 또는 회원 탈퇴 커밋 뒤(글마다) | 10초 |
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

- `memberId`는 1 이상의 정수입니다. AI 서비스는 이 값으로만 검색하거나 읽을 글을 거릅니다.
- `history`는 같은 채팅방의 지난 질문·답입니다(오래된 것부터). `role`은 `user`(질문)·`assistant`(튜터 답)이고, 항상 `user`로 시작합니다. 새 채팅이면 빈 배열입니다.
- Spring은 그 방의 지난 질문·답을 모두 보냅니다. 요청이 지나치게 커지지 않게 넉넉한 안전 상한은 둘 수 있지만, 모델에 맞게 자르지는 않습니다. 이번 질문(`question`)은 `history`에 넣지 않습니다.
- AI 서비스는 모델이 한 번에 읽을 수 있는 길이 안에서 앞 대화를 씁니다. 넘치면 오래된 질문·답부터 버립니다.
- AI 서비스는 `history`의 지난 질문(`user`)만 모델에 넣어, 이번 질문이 무엇을 가리키는지(예: "그거") 알게 합니다. 지난 튜터 답(`assistant`)은 모델에 넣지 않습니다. 모델이 지난 답을 이번에 찾은 TIL보다 앞세워 되풀이하는 것을 막기 위해서입니다. 출처(`sources`)는 이번 검색 결과로만 만듭니다.

요청이 검증을 통과하면 AI 서비스는 200과 `Content-Type: text/event-stream`으로 응답하고, 아래 이벤트를 차례로 보냅니다. 이벤트의 `data`는 한 줄짜리 JSON입니다.

| event | data | 언제 |
| --- | --- | --- |
| `progress` | `{"step": "...", "message": "..."}` | 처리 단계가 바뀔 때. 모델을 부를 때마다 `generating`("답을 만드는 중…"), Tool을 실행할 때마다 `searching`("내 TIL에서 찾는 중…")이 옵니다. `message`는 화면에 그대로 보여 줄 문구입니다 |
| `delta` | `{"text": "..."}` | 답의 글자 조각. 받은 순서대로 이어 붙이면 답이 됩니다 |
| `done` | `{"answer": "...", "sources": [...]}` | 마지막 이벤트. `answer`는 `delta`를 모두 이어 붙인 답입니다 |
| `error` | `{"code": "...", "message": "..."}` | 스트림을 연 뒤 실패했을 때. `code`는 `AI_RATE_LIMITED`나 `AI_UNAVAILABLE`이고, 이 이벤트 뒤에 스트림이 닫힙니다 |

```text
event: progress
data: {"step":"generating","message":"답을 만드는 중…"}

event: delta
data: {"text":"12/03 TIL에 "}

event: done
data: {"answer":"12/03 TIL에 ...","sources":[{"postId":42,"title":"JPA 연관관계와 N+1","studyDate":"2026-12-03"}]}
```

- 스트림은 `progress`와 `delta`가 0번 이상 오고, `done`이나 `error` 가운데 하나로 끝납니다. `progress`는 `delta` 사이에도 올 수 있습니다. `done`이나 `error` 없이 끝난 스트림은 실패로 봅니다.
- `step`은 영문 코드이고, Spring은 모르는 `step`도 그대로 넘깁니다. 지금 `step`은 `searching`(내 TIL에서 찾는 중…)과 `generating`(답을 만드는 중…) 두 가지입니다.
- 어느 Tool을 부를지, 검색어를 바꿔 몇 번 다시 찾을지는 튜터(모델)가 정하므로 `progress`의 순서와 횟수는 질문마다 다릅니다. AI 서비스는 모델을 부를 때마다 `generating`을, Tool(내 TIL 검색, 최근 N일 글 목록, 과목별 글 개수)을 하나 부를 때마다 `searching`을 보냅니다. 예를 들어 내 글 내용이나 최근 글 목록을 물으면 `generating` → `searching` → `generating` → `delta` … 순서이고, 인사처럼 Tool을 부르지 않는 질문은 `generating` → `delta` … 순서입니다. 화면은 마지막으로 받은 `progress`만 보여 주면 됩니다.
- 보낼 이벤트가 15초 동안 없으면 AI 서비스는 `: ping` 주석 줄을 보냅니다. Spring은 이 줄을 무시합니다.
- `sources`는 답의 근거가 된 글 목록이고, 같은 postId는 한 번만 들어갑니다. 기록 조회 Tool(`my_recent_tils`, `my_til_count_by_category`)로만 답했으면 빈 배열입니다.
- 다시 찾아도 TIL에서 근거를 찾지 못하면 튜터는 "TIL에 관련 기록이 없어요"라고 답하고, 일반 지식으로 설명하지 않습니다. 이때 `sources`는 빈 배열입니다.
- Spring은 이벤트(`: ping` 포함) 사이를 30초까지 기다립니다. 요청 전체 시간에는 제한을 두지 않습니다. 대신 AI 서비스가 OpenAI 호출과 DB 조회(PGvector, MariaDB)마다 시간 제한을 따로 둡니다.

### POST /internal/index

```json
{ "postId": 42, "memberId": 7, "title": "JPA 연관관계와 N+1",
  "category": "DB", "studyDate": "2026-12-03", "content": "## 문제\n..." }
```

| 필드 | 타입 | 규칙 |
| --- | --- | --- |
| postId | 정수 | 필수, 1 이상 |
| memberId | 정수 | 필수, 1 이상, 글 작성자 |
| title | 문자열 | 1~100자 |
| category | 문자열 | 필수, 과목 이름(예: `DB`) |
| studyDate | 문자열 | 필수, `YYYY-MM-DD` |
| content | 문자열 | 1~20,000자, 마크다운 |

같은 postId로 다시 부르면 AI 서비스는 예전 조각을 지우고 새로 색인합니다. 그래서 Spring은 수정과 재시도에 같은 API를 씁니다.

AI 서비스는 본문을 조각으로 나누고 조각마다 앞에 `[제목 / 날짜]`를 붙여 임베딩합니다. 색인이 실패하면 429 `AI_RATE_LIMITED`(OpenAI 호출 한도)나 503 `AI_UNAVAILABLE`(OpenAI·PGvector 오류, 시간 초과)을 돌려줍니다. 최악에는 Spring의 10초를 넘길 수 있지만, 같은 요청을 다시 보내도 결과가 같으므로 Spring은 실패한 글을 기동할 때 다시 보내면 됩니다.

### DELETE /internal/index/{postId}

경로의 postId는 1 이상의 정수입니다. AI 서비스는 그 글의 조각을 모두 지웁니다. 조각이 없어도 204를 돌려주므로, Spring이 같은 요청을 다시 보내도 결과가 같습니다.

### 오류 코드

아래 표의 "화면이 받는 응답" 열은 `/internal/chat`에만 적용합니다. `/internal/chat`에서 스트림을 열기 전의 오류는 HTTP 상태와 `{code, message}` 본문으로 오고, 스트림을 연 뒤의 오류는 200 스트림 안의 `error` 이벤트로 옵니다.

| 상태 | code | 언제 | 화면이 받는 응답 |
| --- | --- | --- | --- |
| 400 | `VALIDATION_FAILED` | 필드 누락·형식 오류 | 400 `INVALID_INPUT` |
| 400 | `QUESTION_TOO_LONG` | 질문 500자 초과 | 400 `INVALID_INPUT` (Spring이 먼저 막으므로 보통은 오지 않음) |
| 401 | `INTERNAL_UNAUTHORIZED` | 내부 토큰 누락·불일치 | 503 `AI_UNAVAILABLE` (Spring은 설정 오류로 로그를 남김) |
| 404 | `NOT_FOUND` | 없는 경로 | 503 `AI_UNAVAILABLE` (Spring은 호출 경로 오류로 로그를 남김) |
| 405 | `METHOD_NOT_ALLOWED` | 경로는 있지만 허용하지 않는 메서드 | 503 `AI_UNAVAILABLE` (Spring은 호출 메서드 오류로 로그를 남김) |
| 429, `/internal/chat`은 `error` 이벤트 | `AI_RATE_LIMITED` | OpenAI 호출 한도 | `error` 이벤트 `AI_RATE_LIMITED` |
| 503, `/internal/chat`은 주로 `error` 이벤트 | `AI_UNAVAILABLE` | OpenAI·DB 오류, 시간 제한 초과, 빈 답, AI 서비스가 처리하지 못한 예외 | 스트림을 열기 전이면 503 `AI_UNAVAILABLE`, 연 뒤면 `error` 이벤트 `AI_UNAVAILABLE` |

- `/api/chat`에서 AI 서비스에 연결하지 못하면 Spring은 503 `AI_UNAVAILABLE`을 돌려줍니다. 스트림을 연 뒤 30초 동안 아무것도 받지 못하거나, `done`·`error` 없이 스트림이 끝나면 Spring은 화면에 `error` 이벤트(`AI_UNAVAILABLE`)를 보내고 스트림을 닫습니다.
- 색인·색인 삭제 호출이 실패하면 Spring은 오류를 로그에만 남깁니다. 글 저장을 되돌리지 않고, TIL API는 원래 성공 응답을 돌려줍니다.

### 색인 상태 (`indexed_at`)

- Spring은 TIL을 작성·수정하는 트랜잭션에서 `indexed_at`을 비웁니다. 커밋 뒤 색인 API가 204를 돌려주면 Spring이 `indexed_at`을 채웁니다.
- Spring은 기동할 때 `indexed_at`이 빈 글이 있으면 먼저 AI 서비스 `GET /health`를 확인하고, 응답하면 그 글들을 색인 API로 다시 보냅니다. AI 서비스가 꺼져 있으면 건너뛰고, `indexed_at`이 비어 있으니 다음 기동 때 다시 보냅니다.
