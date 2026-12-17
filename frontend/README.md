# FE1 인증과 학습 튜터

`npm ci` 후 `npm run dev`를 실행하고 `http://localhost:3000/login`에 접속합니다. Spring Boot 서버의 기본 주소는 `http://localhost:8080`입니다. 다른 주소를 사용한다면 `.env.example`을 참고해 `.env.local`의 `BACKEND_API_URL`을 설정합니다.

| 화면 동작 | Spring Boot API | 요청과 화면 처리 |
| --- | --- | --- |
| 로그인 | POST `/api/auth/login` | 로그인 아이디(가입 이메일)와 비밀번호를 `{email, password}`로 전달합니다. 성공 시 `accessToken`을 Next.js의 HttpOnly 세션 쿠키에 넣고 `/tils`로 이동합니다. |
| 회원가입 | POST `/api/auth/signup` | `{email, password, nickname}`을 전달합니다. 이메일 중복 응답은 해당 칸에 표시하고 가입 성공 시 로그인 화면으로 이동합니다. 비밀번호 확인은 화면에서 검사합니다. |
| 로그인 상태·닉네임 | GET `/api/members/me` | 이미 로그인한 사용자가 로그인 화면을 열면 `/tils`로 이동합니다. 학습 튜터 헤더에는 현재 회원의 닉네임을 표시합니다. |
| 대화 읽기 | GET `/api/chat/messages?page=0&size=20&sort=createdAt,desc&sort=id,desc` | 최근 기록을 시간순으로 배치합니다. 응답이 페이지 형식이면 이전 페이지를 불러올 수 있습니다. |
| 질문하기 | POST `/api/chat` | `{question}`을 보내고 SSE의 `progress`를 순서대로 표시합니다. `done`이 오면 진행 과정을 접고 `answer`와 `sources`를 표시합니다. |
| 출처 확인 | GET `/api/tils/{id}` | 서버에서 출처 글의 유무를 확인합니다. 출처 링크는 FE2 상세 화면으로 이어집니다. |

로그인 폼의 제출 이벤트는 `lib/api/auth.ts`에서 같은 출처의 Next.js API로 요청을 보냅니다. Next.js가 Spring에 전달하고, 이후 보호된 요청에는 쿠키에서 읽은 JWT를 `Authorization: Bearer` 헤더에 붙입니다. 챗봇 요청은 스트림을 읽기 위해 `fetch`를 사용합니다. `error` 이벤트나 완료되지 않은 스트림을 받으면 질문을 남겨 두고 다시 보내기 버튼을 표시합니다.

질문과 답을 `chat_message`에 기록하는 작업은 Spring의 `POST /api/chat`에서 처리합니다. 프런트엔드는 브라우저 저장소에 대화 기록을 저장하지 않습니다. `/tils`와 `/tils/{id}`는 팀의 FE2 화면과 합쳐서 실행합니다. FE1 브랜치에서 튜터를 먼저 확인하려면 로그인 후 `http://localhost:3000/chat`에 직접 접속합니다.

[FE1 작업 지도](https://claude.ai/artifact/FVpxS8hgGPGK9MwFPwBJxq#fe1) · [Figma 학습 튜터 시안](https://www.figma.com/design/pMXnZ86Og60r31RDNMnj3c?node-id=12-575)

