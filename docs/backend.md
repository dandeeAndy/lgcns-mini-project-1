# 5. Backend 개발 명세서

[README](../README.md) · 12/20 `develop` 기준(#44까지) · BE1 · BE2 · 제출용 정리본은 [5. Backend개발명세서](../%EC%82%B0%EC%B6%9C%EB%AC%BC/5.%20Backend%EA%B0%9C%EB%B0%9C%EB%AA%85%EC%84%B8%EC%84%9C.md)

Java 17 · Spring Boot 4.0.10 · Maven · Spring Web MVC · Spring Data JPA · Validation · Spring Security · jjwt 0.12.7 · Spring Mail · Lombok · MariaDB 드라이버 · 테스트용 H2

## 구조

`backend/src/main/java/com/lgcns/miniproject1/` 아래에 도메인별 패키지를 둡니다. 각 도메인은 `Controller → Service → Repository` 3계층이고, 엔티티를 응답으로 내보내지 않고 DTO로 바꿉니다. [엔티티와 관계](database.md) · [요청·응답 계약](api.md)

| 패키지 | 담당 | 주요 클래스 | 책임 |
| --- | --- | --- | --- |
| `config` | BE1 | `SecurityConfig` | 보안 필터 체인, CORS, BCrypt |
| `security` | BE1 | `JwtTokenProvider`, `JwtAuthenticationFilter`, `MemberPrincipal`, `SecurityUtil`, `JsonSecurityErrorHandler`, `CustomUserDetailsService` | JWT 발급·검증, 로그인 사용자 꺼내기, 401·403을 공통 오류 JSON으로 |
| `exception` | BE1 | `ErrorCode`, `BusinessException`, `GlobalExceptionHandler` | 예외를 공통 오류 형식으로 바꾸는 단일 지점 |
| `common` | BE1 | `ApiResponse`, `PageResponse` | 공통 응답 `{success, code, message, data}`, 페이지 응답 |
| `member` | BE1 | `AuthController`, `AuthService`, `MemberController`, `MemberService`, `MemberWithdrawalService`, `PasswordResetService`, `PasswordResetMailSender`, `Member`, `PasswordResetKey` | 가입·로그인·로그아웃, 중복 확인, 아이디 찾기, 비밀번호 재설정, 내 정보·닉네임 수정, 회원 탈퇴(#33) |
| `category` | BE1 | `CategoryController`, `CategoryService`, `CategoryInitializer`, `Category` | 과목 목록, 기본 과목 5개 넣기 |
| `chat` | BE1 | `ChatController`, `ChatService`, `ChatHistoryService`, `ChatRoom`, `ChatMessage` | `POST /api/chat` SSE 중계, 대화방·대화 기록 저장과 조회 |
| `aiclient` | BE1 | `AiClient`, `AiChatRequest`, `AiChatStream`, `AiChatEvent`, `AiIndexRequest` | AI 서비스 호출의 유일한 지점 |
| `til` | BE2 | `TilController`, `TilService`, `TilPostRepository`, `TilDTO`, `TilPost`, `TilSavedEvent`, `TilDeletedEvent` | TIL CRUD, 목록 필터·검색·페이징, 작성자 확인, 색인 이벤트 발행 |
| `til` (색인) | BE2 | `TilIndexer` | 커밋 뒤 색인·색인 삭제 요청, 기동 재색인 (#26·#29) |

## 설정

### DataSource는 MariaDB 하나

강사 가이드는 DataSource 2개(업무 DB + 벡터 DB)를 권하지만, 이 프로젝트는 **AI 기능을 Python 서비스로 나눴기 때문에 Spring은 MariaDB DataSource 하나만** 씁니다. PGvector 연결, `PgVectorStore`, Spring AI 의존성은 Spring에 두지 않고 AI 서비스가 맡습니다. 그래서 별도의 `DataSourceConfig` 없이 Spring Boot 자동 설정(`spring.datasource.*`)을 씁니다.

### `application.properties`

비밀 값은 파일에 쓰지 않고 저장소 루트 `.env`에서 읽습니다(`spring.config.import=optional:file:../.env[.properties],optional:file:.env[.properties]`). OS 환경변수가 있으면 그 값이 먼저입니다.

| 키 | 값 | 설명 |
| --- | --- | --- |
| `spring.datasource.url` | `jdbc:mariadb://${TIL_DB_HOST:localhost}:${TIL_DB_PORT:3306}/${TIL_DB_NAME:til_db}` | 계정은 `TIL_DB_USERNAME`, `TIL_DB_PASSWORD` |
| `spring.jpa.hibernate.ddl-auto` | `update` | 엔티티를 보고 테이블·컬럼을 만듦 |
| `spring.jpa.properties.hibernate.default_batch_fetch_size` | `100` | 지연 로딩을 100개씩 묶어 N+1 완화 |
| `spring.jpa.open-in-view` | `false` | 조회는 Service 트랜잭션 안에서 끝내고 DTO로 바꿈 |
| `jwt.secret`, `jwt.expiration-minutes` | `JWT_SECRET`(32자 이상), `JWT_EXPIRATION_MINUTES`(기본 60) | JWT 서명 키와 수명 |
| `spring.mail.*` | 기본 `localhost:1025`(Mailpit) | 비밀번호 재설정 메일 |
| `app.password-reset.expiration-minutes` | `30` | 보안키 유효 시간 |
| `ai.service-url`, `ai.internal-token` | `AI_SERVICE_URL`(기본 `http://localhost:8000`), `AI_INTERNAL_TOKEN` | AI 서비스 주소와 내부 토큰 |
| `app.cors.allowed-origins` | `CORS_ALLOWED_ORIGINS`(기본 `http://localhost:3000`) | 허용할 화면 주소 |

테스트는 `src/test/resources/application-test.properties`의 H2 메모리 DB(`create-drop`)와 테스트 전용 가짜 `jwt.secret`을 씁니다.

## 인증·인가

1. **공개 API**는 POST `/api/auth/signup`, `login`, `find-id`, `check-username`, `check-email`, `check-nickname`, `password-reset/request`, `password-reset/confirm`과 `/actuator/health`입니다. 나머지는 모두 인증이 필요합니다.
2. **로그인**하면 `JwtTokenProvider`가 회원 번호·아이디·권한을 담고 `JWT_SECRET`으로 HMAC 서명한 토큰을 발급합니다. 비밀번호는 BCrypt 해시로만 저장하고 비교합니다.
3. **요청마다** `JwtAuthenticationFilter`가 `Authorization: Bearer` 토큰을 검증하고 `MemberPrincipal`을 SecurityContext에 넣습니다. 세션은 만들지 않습니다(STATELESS). 토큰을 헤더로만 받으므로 CSRF는 끕니다.
4. **로그인 사용자**는 컨트롤러에서 `SecurityUtil.currentMemberId()`로만 얻습니다. 화면이 보낸 회원 번호는 받지 않습니다.
5. **작성자 확인**은 서비스가 합니다. TIL은 `getOwnedPost()`가 없는 글이면 404 `TIL_NOT_FOUND`, 남의 글이면 403 `TIL_FORBIDDEN`을 던집니다. 목록 쿼리에는 항상 `member_id` 조건이 들어갑니다. 대화방도 남의 방이면 404 `CHAT_ROOM_NOT_FOUND`입니다.
6. **오류 응답**은 인증 실패(401)·권한 없음(403)을 `JsonSecurityErrorHandler`가, 나머지는 `GlobalExceptionHandler`가 공통 형식으로 바꿉니다. 스택 트레이스와 SQL은 응답에 넣지 않습니다. 새 예외는 `ErrorCode`에 추가합니다.
7. **CORS**는 `CORS_ALLOWED_ORIGINS`의 주소만, 메서드 GET·POST·PUT·PATCH·DELETE·OPTIONS와 헤더 `Authorization`·`Content-Type`만 허용합니다.

## TIL 글 (BE2)

| 기능 | 구현 |
| --- | --- |
| 목록 | `GET /api/tils?categoryId=&q=&from=&to=&page=`. 요청의 `sort`·`size`는 쓰지 않고 학습 날짜 최신순(같은 날짜면 나중 글 먼저) 10개로 고정. 과목·제목·학습 날짜 범위는 값이 있을 때만 거는 쿼리 하나(`findMyTils`)로 조회(#34) |
| 날짜 범위 | `from`·`to`(`yyyy-MM-dd`)는 그날도 포함하고 하나만 줘도 됨. 형식이 틀리거나 `from`이 `to`보다 뒤면 400 `INVALID_INPUT`(뒤바뀐 경우 `data.errors.to`) |
| 검색 | 제목에 대소문자를 무시하고 포함 검색. `%`·`_`는 `ESCAPE '!'`로 글자 그대로 찾음 |
| N+1 방지 | 목록·상세 쿼리에 `JOIN FETCH t.category`, COUNT 쿼리는 JOIN 없이 따로 지정 |
| 작성 | `memberRepository.getReferenceById()`로 회원 SELECT 없이 FK만 저장 |
| 본문 컬럼 | `@Lob` + `columnDefinition = "MEDIUMTEXT"`. 타입을 비우면 MariaDB에 TINYTEXT(255바이트)로 만들어져 한글 약 85자에서 저장이 실패했음(#36). 예전 DB도 서버를 한 번 켜면 `ddl-auto=update`가 컬럼 타입을 바꿈(#37) |
| 수정 | 변경 감지(Dirty Checking). `TilPost.update()` 한 곳에서 값을 바꾸고 `indexed_at`을 비움 |
| 응답 | 상세는 `TilDTO.Response`, 목록 카드는 본문 대신 100자 `preview`를 담은 `TilDTO.SimpleResponse` |
| 색인 연결 | 저장·수정·삭제마다 `TilSavedEvent`·`TilDeletedEvent`를 발행. 받는 쪽은 아래 `TilIndexer` |

## AI 서비스 호출

Spring은 AI 서비스를 `AiClient` 한 곳에서만 부릅니다. 모든 요청에 `X-Internal-Token: {AI_INTERNAL_TOKEN}`을 붙입니다. 연결 제한은 2초입니다. 질문(SSE)은 스트림을 줄 단위로 읽어야 해서 `HttpURLConnection`으로, 색인·색인 삭제·상태 확인은 Spring `RestClient`로 부릅니다.

| 메서드 | 내부 API | 읽기 제한 | 실패하면 |
| --- | --- | --- | --- |
| `openChat(memberId, question, history)` | `POST /internal/chat` (SSE) | 이벤트 사이 30초 | 스트림을 열기 전이면 503 `AI_UNAVAILABLE`·429 `AI_RATE_LIMITED`, 연 뒤면 `error` 이벤트 |
| `index(AiIndexRequest)` | `POST /internal/index` | 10초 | `RestClientException` |
| `deleteIndex(postId)` | `DELETE /internal/index/{postId}` | 10초 | `RestClientException` |
| `isHealthy()` | `GET /health` | 2초 | `false` (예외 없음) |

### 학습 튜터 중계 (BE1)

- `ChatController`는 `@Valid`로 질문을 검사합니다. 공백만 있거나 500자를 넘으면 AI 서비스를 부르지 않고 400입니다.
- `ChatService`는 `roomId`가 있으면 그 방의 지난 질문·답을 `history`로 붙여 AI 서비스를 부르고(`ChatHistoryService`: 그 방의 질문·답을 모두 보내고, 안전 상한은 최근 200줄·합쳐 120,000자. 모델에 맞게 자르는 일은 AI 서비스가 함), 받은 `progress`·`delta`·`done`·`error`를 `SseEmitter`로 화면에 그대로 넘깁니다.
- `done`을 받으면 질문과 답·출처를 저장하고(새 채팅이면 대화방도 이때 만듦), `roomId`·`toolName`을 더한 `done`을 화면에 보냅니다. AI 서비스가 쓴 Tool을 알려 주지 않아 `toolName`은 지금 늘 `null`입니다.

### 색인 (BE2, #26·#29)

- `TilIndexer`는 `@TransactionalEventListener(AFTER_COMMIT)`로 이벤트를 받아 커밋이 끝난 뒤에만 `AiClient.index()`·`deleteIndex()`를 부릅니다. 롤백된 요청(403·404 등)은 AI를 부르지 않습니다.
- 204를 받으면 `TilService.markIndexed()`가 새 트랜잭션(`REQUIRES_NEW`)에서 `indexed_at`만 UPDATE합니다.
- 실패하면 예외를 잡아 경고 로그만 남깁니다. 로그에는 postId와 실패 이유(AI 서비스가 응답했으면 `HTTP 503` 같은 상태 코드, 연결 실패·시간 초과면 예외 종류)만 남기고 제목·본문·응답 본문은 남기지 않습니다(#29). 글 저장은 되돌리지 않고 TIL API 응답도 바꾸지 않습니다.
- 서버가 요청을 받을 준비가 되면(`ApplicationReadyEvent`) `indexed_at`이 빈 글이 있을 때 먼저 `isHealthy()`로 AI 서비스를 확인하고, 응답하면 그 글을 모두 다시 색인합니다. AI 서비스가 꺼져 있으면 경고 로그 한 줄("미색인 N건은 다음 기동 때 다시 보낸다")만 남기고 건너뜁니다(#29).

### 회원 탈퇴 (BE1, #33)

- `POST /api/members/me/withdraw`에 비밀번호를 보내면 `MemberWithdrawalService`가 한 트랜잭션에서 비밀번호를 확인하고 대화 → 대화방 → 비밀번호 재설정 보안키 → TIL → 회원 순서로 지웁니다. 비밀번호가 틀리면 400 `WRONG_PASSWORD`이고 아무것도 지우지 않습니다.
- 지운 글마다 `TilDeletedEvent`를 발행해, 커밋 뒤 `TilIndexer`가 AI 색인을 지웁니다. AI 서비스가 꺼져 색인 삭제가 실패해도 탈퇴는 그대로 끝납니다(#43 테스트).
- 탈퇴한 계정의 토큰은 401이 되고, 같은 아이디·이메일·닉네임으로 다시 가입할 수 있습니다.

## 테스트

테스트는 실제 AI 서비스를 부르지 않습니다. AI 클라이언트는 `@MockitoBean`으로 바꿉니다. #43 기준으로 `./mvnw test` 158개가 모두 통과합니다.

| 테스트 | 종류 | 확인하는 것 |
| --- | --- | --- |
| `TilPostRepositoryTest` | `@DataJpaTest` + H2 | 내 글만 조회, 과목·제목·날짜 범위 필터와 페이징, `JOIN FETCH`, 본문 `MEDIUMTEXT`와 한글 20,000자 저장 |
| `ChatRepositoryTest` (#43) | `@DataJpaTest` + H2 | 내 대화방만 찾음, 최근 대화순 정렬·페이징, 그 방의 대화만 최신부터, 앞 대화 개수 상한 |
| `ChatQueryCountTest` (#43) | `@SpringBootTest` + Hibernate Statistics | 채팅 목록·지난 대화·앞 대화의 SQL 수가 데이터 양과 상관없이 같음(N+1 점검) |
| `TilServiceTest` | `@SpringBootTest` + H2 | 작성자 확인 403·404, 정렬·크기 고정, 검색어 이스케이프, 이벤트 발행 |
| `TilControllerTest` | `@WebMvcTest` | 주소·상태 코드·JSON, 입력 검증 400(본문 20,001자, 날짜 형식·역순), 401 |
| `TilIndexerTest`, `TilIndexIntegrationTest` | Mockito / 실제 커밋 | 커밋 뒤 색인 요청, 실패해도 저장 유지, 기동 재색인(#26), 재색인 전 AI 상태 확인(#29) |
| `AuthApiIntegrationTest`, `DuplicateCheckApiIntegrationTest`, `PasswordResetApiIntegrationTest`, `MemberNicknameApiIntegrationTest` 등 | 통합 | 가입·로그인·중복·재설정·닉네임 |
| `MemberWithdrawApiIntegrationTest` | 통합 | 내 데이터만 삭제와 글마다 색인 삭제, 탈퇴 뒤 토큰 401, 비밀번호 오류 400. #43에서 AI가 꺼져도 탈퇴 유지, 같은 아이디·이메일·닉네임으로 재가입 추가 |
| `ChatApiIntegrationTest`, `AiClientTest` | 통합 | SSE 중계, 대화 기록 저장, AI 오류 변환 |
| `JwtTokenProviderTest` | 단위 | 토큰 발급·검증·만료 |

## 실행 검증 기록

```bash
docker compose up -d mariadb        # DB만 (AI 서비스까지면 docker compose up -d --build)
cd backend
./mvnw test                         # 실행 권한이 없으면 sh mvnw test
./mvnw spring-boot:run              # http://localhost:8080
```

- [ ] 새 PC에서 MariaDB 연결 후 기동, 가입·로그인, 토큰 없는 요청 401
- [ ] 다른 계정의 TIL 조회·수정·삭제 403, 없는 글 404
- [ ] 목록 마지막 페이지와 빈 목록, 빈 질문·500자 초과 질문이 LLM 호출 없이 400
- [ ] AI 서비스를 끈 채로 글 작성 → 저장 성공·`indexed: false` → AI를 켜고 Spring 재시작 → `indexed: true`
