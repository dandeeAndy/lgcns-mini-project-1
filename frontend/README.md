# FE1 인증과 학습 튜터

FE1·FE2 전체 화면의 API 연결 현황, 실제 서버 검증 결과와 한계는 [API 연결 검증 기록](../docs/fe1-api-verification.md)을 참고합니다. 재실행은 Spring JAR를 빌드한 뒤 `npm run test:api`로 할 수 있습니다.

Docker Compose를 시작한 뒤 `backend/`에서 별도 터미널로 `.\mvnw.cmd spring-boot:run`을 실행해 둡니다. Spring이 기본 포트 8080에서 실행되어야 회원가입 중복 확인과 로그인이 동작합니다. `frontend/`에서 `npm ci` 후 `npm run dev`를 실행하고 `http://localhost:3000/login`에 접속합니다. Spring Boot 서버의 기본 주소는 `http://localhost:8080`입니다. 다른 주소를 사용한다면 `.env.example`을 참고해 `.env.local`의 `BACKEND_API_URL`을 설정합니다.

Docker DB를 아직 실행하지 않았다면 Windows PowerShell에서 `frontend/scripts/start-local-test-backend.ps1`로 H2 파일 DB를 사용하는 임시 Spring 서버를 실행할 수 있습니다. 계정은 이 로컬 DB에 저장되며 프런트엔드 코드에 고정되지 않습니다. 서버를 재시작해도 같은 로컬 DB를 사용합니다. AI 서비스가 없으면 로그인과 `/chat` 진입은 가능하지만 챗봇 답변은 받을 수 없습니다.

| 화면 동작 | Spring Boot API | 요청과 화면 처리 |
| --- | --- | --- |
| 로그인 | POST `/api/auth/login` | 아이디와 비밀번호를 `{username, password}`로 전달합니다. 성공 시 `accessToken`을 Next.js의 HttpOnly 세션 쿠키에 넣고 `/tils`로 이동합니다. |
| 회원가입 | POST `/api/auth/signup` | `{username, email, nickname, password}`를 전달합니다. 중복 응답은 해당 칸에 표시하고 가입 성공 시 로그인 화면으로 이동합니다. 비밀번호 확인은 화면에서 검사합니다. |
| 로그인 상태·닉네임 | GET `/api/members/me` | 이미 로그인한 사용자가 로그인 화면을 열면 `/tils`로 이동합니다. 학습 튜터 헤더에는 현재 회원의 닉네임을 표시합니다. |
| 대화방 목록 | GET `/api/chat/rooms?page=0&size=20` | 최근 대화방부터 사이드 목록에 표시합니다. /chat은 새 대화로 시작하고, 방을 선택하면 URL에 room 번호가 반영되어 새로고침해도 선택한 방이 열립니다. 새 대화 버튼으로 새 질문을 시작합니다. |
| 대화 읽기 | GET `/api/chat/messages?roomId=1&page=0&size=50` | 선택한 대화방의 최근 기록을 불러옵니다. 이전 페이지도 이어서 불러올 수 있습니다. |
| 질문하기 | POST `/api/chat` | 새 대화는 `{question}`, 이어 쓰기는 `{question, roomId}`를 보냅니다. `done`의 `roomId`를 다음 질문에 사용하고, `answer`와 `sources`를 표시합니다. |
| 출처 확인 | GET `/api/tils/{id}` | 서버에서 출처 글의 유무를 확인합니다. 출처 링크는 FE2 상세 화면으로 이어집니다. |

로그인 폼의 제출 이벤트는 `lib/api/auth.ts`에서 같은 출처의 Next.js API로 요청을 보냅니다. Next.js가 Spring에 전달하고, 이후 보호된 요청에는 쿠키에서 읽은 JWT를 `Authorization: Bearer` 헤더에 붙입니다. 챗봇은 `progress`의 처리 단계와 `delta`의 부분 답변을 도착하는 대로 표시합니다. 처리 과정은 답변을 받는 도중에도 접고 펼칠 수 있습니다. `done`이 오면 최종 답변과 출처를 표시합니다. 사용자가 직접 선택한 펼침 상태를 유지하며, 조작하지 않은 과정은 자동으로 접습니다. 목록을 접거나 펼쳐도 진행 중인 요청과 처리 과정의 펼침 상태는 유지됩니다. `error` 이벤트나 완료되지 않은 스트림을 받으면 질문을 남겨 두고 다시 보내기 버튼을 표시합니다.

질문과 답을 `chat_message`에 기록하는 작업은 Spring의 `POST /api/chat`에서 처리합니다. 프런트엔드는 브라우저 저장소에 대화 기록을 저장하지 않습니다. `done`을 받은 뒤 목록을 갱신하고, 새로고침하면 Spring의 대화방 목록과 선택한 방의 메시지를 다시 조회합니다. 처리 단계와 펼침 선택은 해당 화면에 머무르는 동안 유지됩니다. 기록 API는 질문, 최종 답변, 출처를 반환하며 새로고침하면 이 항목들이 복원됩니다. `/tils`와 `/tils/{id}`는 세션을 확인한 뒤 같은 출처의 TIL API에서 목록과 상세를 읽습니다. FE1 브랜치에서 튜터를 먼저 확인하려면 로그인 후 `http://localhost:3000/chat`에 직접 접속합니다.

실제 저장·복원을 확인할 때는 DB·AI 서비스·Spring을 켜고 로그인한 뒤 `/chat`에서 새 대화로 질문합니다. `done`이 온 후 새로고침해 같은 질문과 답변이 표시되는지 확인합니다. 브라우저 네트워크 탭에서는 `GET /api/chat/rooms`에 새 방이, `GET /api/chat/messages?roomId=...`에 질문과 답변이 모두 포함되어야 합니다. 같은 방에서 다시 질문하면 `POST /api/chat` 요청에 그 `roomId`가 들어가야 합니다.

[FE1 작업 지도](https://claude.ai/artifact/FVpxS8hgGPGK9MwFPwBJxq#fe1) · [Figma 학습 튜터 시안](https://www.figma.com/design/pMXnZ86Og60r31RDNMnj3c?node-id=175-895)

