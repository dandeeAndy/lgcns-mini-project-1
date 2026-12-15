# 4. API 설계서

[README](../README.md) · [강사 템플릿](https://github.com/inspirecamp7/Project_Guide/blob/main/0.%EA%B0%9C%EB%B0%9C%EC%82%B0%EC%B6%9C%EB%AC%BC%EB%AC%B8%EC%84%9C%ED%85%9C%ED%94%8C%EB%A6%BF/4.%20API%EC%84%A4%EA%B3%84%EC%84%9C.md) · **설계 초안** · B 취합, A·C·D·E·F 검토

## 공통 계약

기준 주소는 `http://localhost:8080/api`입니다. 요청과 응답은 JSON이며 가입·로그인 외에는 `Authorization: Bearer {accessToken}`을 사용합니다. 토큰 수명은 첫날 합의합니다. 아래 경로는 기준 주소 뒤에 붙입니다.

```json
{"success":true,"data":{"id":7,"title":"스프링 읽기"}}
```

```json
{"success":false,"error":{"code":"INVALID_INPUT","message":"질문을 1~500자로 입력해 주세요."}}
```

| 상태 | 화면 처리 |
| --- | --- |
| 200 / 201 / 204 | 조회·변경 성공 / 신규 생성 / 삭제 성공(본문 없음) |
| 400 / 401 / 403 | 입력 오류 표시 / 로그인으로 이동 / 권한 안내 |
| 404 / 409 | 대상 없음 / 중복 가입이나 삭제 불가 안내 |
| 429 / 503 | 요청 제한·외부 서비스 오류 시 재시도 안내 |

## 인증과 업무

| 담당 | 메서드와 경로 | 요청 | 성공 시 data 또는 상태 |
| --- | --- | --- | --- |
| A | POST `/auth/signup` | email, password, nickname | 201 · id, nickname |
| A | POST `/auth/login` | email, password | accessToken, nickname |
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

D가 `POST /ai/chat`을 맡습니다. 아래는 실제 호출 전 화면 개발에 사용할 예시입니다.

```json
{"question":"출석은 몇 번 기록되나요?"}
```

```json
{"success":true,"data":{"answer":"회차마다 한 번만 기록됩니다.","sources":["운영 규칙 3항"]}}
```

공백 또는 500자 초과는 모델 호출 전 400으로 처리합니다. Tool 응답은 `sources`가 빈 배열이어도 정상입니다. 브라우저는 회원 번호를 보내지 않습니다. 문서는 로컬에서 일괄 적재하고, OpenAI 호출은 서버의 Spring AI를 통해서만 수행합니다. [질문별 기대 동작](ai.md)을 함께 확인하세요.
