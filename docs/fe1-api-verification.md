# FE1·FE2 화면 API 연결 검증

검증일: 2026-12-18. 작업 브랜치: `feature/fe1-api`.

## 브랜치와 변경 내용

- `feature/fe1`에 `origin/develop`의 `6975c31`을 병합(`1df6fd8`)한 뒤 `feature/fe1-api`로 병합(`c9464e4`)했다. 기존 날짜 필터 클라이언트 변경도 유지했다.
- 회원가입 아이디·이메일·닉네임 중복 확인을 Next 프록시와 화면에 연결했다. 350ms 지연 후 검사하며 이전 요청을 취소한다. 중복·실패·확인 중 상태와 재시도를 표시하고 사용 가능 확인 후 가입할 수 있다.
- 가입과 비밀번호 재설정의 비밀번호 규칙을 Spring `MemberRules`에 맞췄다(ASCII 영문·숫자·특수문자 8~20자, 영문과 비영문 조합).
- TIL 목록에 학습 시작일·종료일을 연결했다. URL과 API의 `from`·`to`를 유지하고 검색 조건 변경 시 첫 페이지로 이동한다. 잘못된 날짜 순서는 안내하며 날짜 초기화도 제공한다.
- 보호된 일반 API의 401을 로그인 만료 화면으로 연결했다. 로그인 실패·회원가입 중복 확인에는 이 리다이렉트를 적용하지 않는다.
- 로그아웃 시 Spring 감사 기록 API를 호출한 뒤 세션 쿠키를 삭제한다. 백엔드가 중단되어도 로컬 로그아웃은 가능하다. 탈퇴 성공·출처 HEAD의 인증 만료도 서버에서 쿠키를 정리한다.
- 탈퇴 요청을 `lib/api/auth.ts`로 모았다. 백엔드·AI 구현은 변경하지 않았다.

## 화면별 연결 현황

| 화면·동작 | Spring API | 확인 내용 |
| --- | --- | --- |
| 회원가입 | POST `/api/auth/signup`, `/api/auth/check-username`, `/api/auth/check-email`, `/api/auth/check-nickname` | 사용 가능·중복·가입·409 처리 |
| 로그인·세션 확인 | POST `/api/auth/login`, GET `/api/members/me` | 실패 401, 쿠키 인증, JWT를 브라우저 JSON에 노출하지 않음 |
| 아이디 찾기 | POST `/api/auth/find-id` | 마스킹된 아이디·이메일 |
| 비밀번호 찾기 | POST `/api/auth/password-reset/request`, `/api/auth/password-reset/confirm` | 로컬 SMTP 수신, 보안키 재사용 차단, 새 비밀번호 로그인 |
| 마이페이지 | GET `/api/members/me`, PATCH `/api/members/me/nickname` | 회원 정보, 닉네임 저장·중복 거절 |
| 로그아웃·탈퇴 | POST `/api/auth/logout`, `/api/members/me/withdraw` | 로그아웃 후 401, 탈퇴 비밀번호 검사, 계정·TIL·대화 삭제와 쿠키 제거 |
| 과목·TIL 목록 | GET `/api/categories`, `/api/tils` | 과목·제목·기간 조합, 시작/종료일 단독 필터, 10개 단위 페이지, 빈 결과 |
| TIL 작성·상세·수정 | POST `/api/tils`, GET·PUT `/api/tils/{id}` | 저장 후 재조회, 마크다운 체크 상태 저장, 입력 검증, 색인 요청 |
| TIL 삭제 | DELETE `/api/tils/{id}` | 삭제 후 404, 색인 삭제 요청 |
| 대화방·대화 기록 | GET `/api/chat/rooms`, `/api/chat/messages` | 대화방 저장, 메시지 복원, 이어 묻기에 이전 대화 전달 |
| 학습 튜터 | POST `/api/chat` | progress/delta/done 중계, sources, 연결 실패 503, error 이벤트, 불완전 스트림 처리 |
| 답변 출처 | Next HEAD `/api/tils/{id}` → Spring GET `/api/tils/{id}` | 존재·삭제 확인, 상세 화면 이동 |
| 계정 격리 | TIL·대화 API | 계정 B에 A의 TIL 목록 없음, 상세·수정·삭제 403, 다른 대화방 404 |

회원가입의 **관심사**는 현재 Spring DTO·API·저장 필드가 없다. 기존 비활성 상태를 유지했으며 저장되는 것처럼 표시하지 않는다. 개발용 preview gateway는 실제 인증 라우트에서 사용하지 않는다.

## 실행 결과

- `npm run lint`: 통과.
- `npm run build`: 통과. develop 병합으로 추가된 `remark-gfm`은 `npm ci`로 설치했다.
- `backend/mvnw.cmd -Dspring.profiles.active=test test package`: 148개 테스트, 실패 0, 오류 0, 건너뜀 0.
- `npm run test:api`: 실제 Next.js → Spring → H2 통합 검증 14개 묶음 통과.
- 브라우저: 가입 중복 안내/성공, 로그인, TIL 작성·상세·수정, 체크 상태 새로고침 복원, 날짜 검색, 튜터 SSE 답변/출처/대화 새로고침 복원, 출처 상세 이동, 마이페이지 닉네임 수정, 로그아웃, 아이디 찾기 결과를 확인했다. 확인한 브라우저 콘솔에 오류가 없었다.

## 재실행

```powershell
cd backend
.\mvnw.cmd '-Dspring.profiles.active=test' test package
cd ../frontend
npm ci
npm run lint
npm run build
npm run test:api
```

`scripts/verify-api.mjs`는 별도 H2 메모리 DB, 테스트 계정, 임시 JWT 비밀키를 사용한다. Spring 18081, Next 13000, AI 대역 18080, SMTP 대역 11025 포트가 비어 있어야 한다. 기존 DB와 설정 파일을 변경하지 않고 종료 시 자신이 시작한 서버를 정리한다. 서버 로그는 출력된 OS 임시 폴더에 저장한다. `npm run test:api -- --keep`은 브라우저 확인용으로 서버를 유지하며 Ctrl+C로 종료한다.

## 검증의 경계

- 테스트 당시 Docker 데몬이 중단되어 있고 저장소의 `.env`가 없었다. MariaDB 실환경 대신 H2의 MariaDB 모드를 사용했다. 일반 `mvnw test`는 기본 프로필의 DB 설정 누락으로 컨텍스트 테스트 1개가 실패하여, 저장소의 `test` 프로필을 지정해 전체를 통과시켰다.
- Spring과 Next는 실제 구현을 실행했다. AI는 SSE·색인 HTTP 프로토콜 대역, SMTP는 로컬 수신 대역이다. 실제 FastAPI/OpenAI/PGvector 검색 품질·임베딩 저장·RAG 계정 격리, MariaDB 연결, 외부 메일 전달까지 검증한 것은 아니다.
- 실제 서비스 최종 확인에는 팀 `.env`와 Docker DB·AI·Mailpit 실행 후 같은 화면 흐름을 다시 확인해야 한다. 특히 TIL 수정·삭제 뒤 실제 검색 결과가 갱신되는지는 AI 실환경에서 확인한다.

## 실제 서비스 추가 검증 — 2026-12-18

사용자가 설정한 `.env`와 실행 중인 Docker 서비스를 사용했다. 현재 브랜치 `feature/fe1`(5c397d5)에 `feature/fe1-api` 작업이 포함됨을 확인했다. 배포 URL은 제공되지 않았으며 사용자도 localhost 환경만 보유한다고 확인했다.

- 실제 경로: Next.js :3000 → Spring :8080 → MariaDB Docker :3308, FastAPI :8000 → OpenAI 및 PGvector :5433.
- Spring 기동 후 제공된 `docker/mariadb/grant-readonly.sh`로 AI 계정에 til_post/category SELECT 권한을 설정했다.
- 테스트 계정 2개를 회원가입 API로 생성해 로그인·회원조회·아이디/이메일/닉네임 중복 확인을 통과했다.
- TIL 작성 후 indexed=true, 날짜·제목 검색, 다른 계정의 목록 격리 및 상세·수정 403을 확인했다.
- 실제 OpenAI 답변에서 테스트 TIL의 캐시 만료 값 37초와 정확한 postId 출처를 확인했다. 다른 계정은 해당 출처/값을 받지 않았다.
- 최근 7일 목록 Tool이 MariaDB의 테스트 TIL을 반환했다.
- 내용을 83초로 수정 후 같은 대화방에서 새 값과 출처가 반환됐다. 삭제 후 새 질문에는 출처와 삭제된 값이 반환되지 않았다.
- SSE done, 대화 기록 저장(질문/답변 2개), 다른 계정 대화방 404, 닉네임 변경·아이디 찾기·로그아웃/재로그인을 통과했다.
- 자동 검증 계정 2개는 회원 탈퇴 API로 정리했다. 사용자에게 별도로 공유한 수동 확인용 계정과 TIL 1개는 유지했다. 자격증명은 이 문서에 저장하지 않는다.
- 실제 Spring SMTP → Mailpit 수신을 확인하고 메일의 보안키로 비밀번호를 재설정했다. 보안키 재사용 400, 이전 비밀번호 로그인 401, 새 비밀번호 로그인 성공을 확인했다.

이번 검증에는 H2나 AI/SMTP 대역을 사용하지 않았다. 현재 확인된 것은 localhost에서 실행되는 실제 서비스 통합이다. 외부 배포 서버, HTTPS/프록시 운영 설정, 외부 이메일 사업자의 실제 배달은 검증하지 않았다. 메일은 Mailpit 수신까지만 확인했다. 관심사 백엔드 계약은 여전히 없다. 프런트/백엔드 수정이 필요한 API 연결 오류는 이번 검증에서 발견하지 못했다.
