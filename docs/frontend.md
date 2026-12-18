# 6. Frontend 개발 명세서

[README](../README.md) · 12/17 `develop` 기준 · FE1 · FE2 · 제출용 정리본은 [6. Frontend개발명세서](../%EC%82%B0%EC%B6%9C%EB%AC%BC/6.%20Frontend%EA%B0%9C%EB%B0%9C%EB%AA%85%EC%84%B8%EC%84%9C.md)

Next.js 16(App Router) · React 19 · TypeScript · `react-markdown` 10 + `remark-gfm` 4 · 글꼴 Outfit, Inter, Noto Sans KR(`@fontsource-variable`)

로컬 화면은 `http://localhost:3000`입니다. 브라우저는 같은 출처의 Next.js `/api/**`만 부르고, Next.js 서버가 Spring Boot(`BACKEND_API_URL`, 기본 `http://localhost:8080`)에 전달합니다. 이 버전의 Next.js는 학습 데이터와 다른 점이 많아서, 코드를 쓰기 전에 `frontend/node_modules/next/dist/docs/`의 해당 가이드를 먼저 읽습니다.

## 폴더 구조

| 폴더 | 두는 것 | 규칙 |
| --- | --- | --- |
| `app/` | 라우트 파일(`page`, `layout`, `loading`, `error`)과 Spring 전달용 라우트 핸들러 `app/api/[...path]/route.ts` | 컴포넌트 폴더(`_components` 포함)를 만들지 않음 |
| `components/<도메인>/` | `auth`, `chat`, `til`, `mypage` 도메인 컴포넌트 | 도메인 화면 로직 |
| `components/common/` | 두 화면 이상에서 쓰는 UI | props만 렌더링. API 호출·도메인 폴더 import 금지 |
| `lib/api/` | `client.ts`, `server.ts`, `auth.ts`, `chat.ts`, `tils.ts` | 백엔드 호출은 여기서만. 컴포넌트에서 `fetch`를 직접 쓰지 않음 |

## 페이지

| 경로 | 담당 | 보호 | 화면과 연동 |
| --- | --- | --- | --- |
| `/` | FE1 | - | `/login`으로 이동 |
| `/login` | FE1 | 로그인 상태면 `/tils`로 | 아이디·비밀번호 → `POST /api/auth/login`. 실패하면 "아이디 또는 비밀번호가 맞지 않습니다." 배너 하나. 가입 직후에는 "가입했어요. 로그인해 주세요." |
| `/signup` | FE1 | - | 아이디·이메일·닉네임·비밀번호·비밀번호 확인. 칸별 검사와 중복 안내 후 `POST /api/auth/signup` |
| `/find-id`, `/find-password` | FE1 | - | 아이디 찾기, 메일 보안키로 비밀번호 재설정 |
| `/tils` | FE2 | 로그인 필요 | 목록. 과목 칩, 검색 조건 [제목](0.3초 debounce)·[날짜](시작일~종료일 패널, 달력으로만·오늘까지), 페이지를 주소(`?category=&q=&mode=&from=&to=&page=`)에 남김. 화면 page는 1부터, API page는 0부터 |
| `/tils/[id]` | FE2 | 로그인 필요 | 상세. 마크다운 본문, 수정 이동, 확인 창 후 삭제. 403·404 안내 |
| `/tils/new`, `/tils/[id]/edit` | FE2 | 로그인 필요 | 작성·수정 공통 폼. 작성란과 미리보기를 좌우로 배치 |
| `/chat` | FE1 | 로그인 필요 | 학습 튜터. 옆에 대화방 목록, 고른 방은 `?room=`으로 주소에 남김 |
| `/mypage` | BE1 (#23) | 로그인 필요 | 계정 정보(아이디·이메일), 닉네임 수정, 로그아웃. 헤더의 닉네임을 누르면 들어옴 |

`/tils/**`는 `app/tils/layout.tsx`에서 세션 닉네임을 확인하고, `/mypage`는 `app/mypage/layout.tsx`에서 세션을 확인해 없으면 `/login`으로 보냅니다. `/chat`은 `app/chat/layout.tsx`에서 세션 쿠키를 확인합니다.

## 컴포넌트

| 폴더 | 컴포넌트 | 하는 일 |
| --- | --- | --- |
| `components/auth` | `AuthForm`, `RecoveryForm`, `useAvailability`, `validation`, `AuthenticatedTils` | 로그인·가입·찾기 폼, 로그인 후 TIL 화면에 API·닉네임을 넘김 |
| `components/chat` | `ChatScreen`, `ChatMessage` | 대화방 목록, 질문 입력(0 / 500자), SSE 진행 표시, 답과 출처 칩, 다시 보내기 |
| `components/til` | `TilProvider`, `TilShell`, `TilLoading`, `list/TilList`·`TilFilterBar`·`TilPagination`·`TilListItem`, `detail/TilDetail`, `form/TilForm`·`formValidation`, `preview/TilPreview`·`previewGateway`, `types` | TIL 화면. `TilProvider`로 받은 `TilGateway`만 써서 서버를 부름 |
| `components/mypage` | `MypageScreen`, `MypageShell`, `MypageProvider`, `AuthenticatedMypage` | 마이페이지. 내 정보 조회, 닉네임 수정, 로그아웃 |
| `components/common` | `AppHeader`, `AppLayout`, `Navigation`, `AuthShell`, `PasswordInput`, `Button`, `Controls`, `Feedback`, `ConfirmDialog`, `CategoryBadge`, `MarkdownView`, `TilCard`, `Chat` | 헤더·버튼·입력·확인 창·과목 배지·마크다운 보기 등 공통 UI |

## 상태 관리

- **로그인 토큰**: 로그인에 성공하면 Next.js 서버(`lib/api/server.ts`)가 `accessToken`을 HttpOnly 쿠키 `til_session`(SameSite=Lax, 운영에서 Secure)에 넣고, 브라우저에는 닉네임만 돌려줍니다. 브라우저 스크립트와 `localStorage`에는 토큰이 없습니다.
- **요청 전달**: `app/api/[...path]/route.ts`가 허용한 경로만 Spring으로 넘깁니다. 그 밖의 경로는 404입니다.
  - 로그인 없이: POST `auth/login`, `auth/signup`, `auth/find-id`, `auth/password-reset/request`, `auth/password-reset/confirm`
  - 쿠키의 토큰을 `Authorization: Bearer`로 붙여서: GET `members/me`, `categories`, `tils`, `tils/{id}`, `chat/rooms`, `chat/messages` · POST `tils`, `chat` · PUT·DELETE `tils/{id}` · PATCH `members/me/nickname` · HEAD `tils/{id}`(출처 글 확인)
- **로그인 만료와 로그아웃**: Spring이 401을 주면 쿠키를 지우고 로그인 화면(`/login?expired=1`)으로 보냅니다. 로그아웃은 마이페이지에서 하며(POST `auth/logout`), Spring을 부르지 않고 Next.js가 쿠키만 지운 뒤 `/login`으로 이동합니다.
- **TIL 화면**: `AuthenticatedTils`가 `TilProvider`에 `tilGateway`(`lib/api/tils.ts`)를 넣고, TIL 컴포넌트는 Context의 `TilGateway`만 씁니다. 개발 서버에서 Provider가 없으면 `previewGateway`의 예시 데이터로 화면을 볼 수 있습니다(새로고침하면 초기화).
- **학습 튜터**: 대화 기록은 브라우저에 저장하지 않습니다. `done`을 받은 뒤 대화방 목록을 다시 불러오고, 새로고침하면 Spring에서 다시 읽습니다. 다음 질문에는 `done`의 `roomId`를 보냅니다.
- 요청 중에는 같은 버튼을 다시 누를 수 없고, 실패하면 입력한 내용을 남겨 둡니다.

## API 연동

| 파일 | 함수 | Spring API |
| --- | --- | --- |
| `client.ts` | `request()`, `ApiError`, `errorText()` | 공통. `{success, data}`에서 `data`를 꺼내고, 실패하면 상태 코드·문구·칸별 오류(`data.errors`)를 `ApiError`로 |
| `auth.ts` | `login`, `signup`, `getMember`, `updateNickname`, `logout`, `findUsername`, `requestReset`, `confirmReset` | `/api/auth/*`, `/api/members/me`, `/api/members/me/nickname` |
| `tils.ts` | `tilGateway.categories·list·detail·create·update·remove` | `/api/categories`, `/api/tils`, `/api/tils/{id}` |
| `chat.ts` | `getRooms`, `getMessages`, `askQuestion`, `isSourceDeleted` | `/api/chat/rooms`, `/api/chat/messages?roomId=`, `POST /api/chat`(SSE), 출처 글이 지워졌는지 `HEAD /api/tils/{id}` |

- **SSE 읽기**: `POST`에 쿠키를 함께 보내야 하므로 `EventSource` 대신 `fetch` 스트림을 읽습니다. 빈 줄로 이벤트를 나누고 `:`로 시작하는 줄은 무시합니다. `progress`는 진행 문구로, `delta`는 답에 이어 붙이고, `done`이 오면 최종 답과 출처를 표시합니다. `error`나 `done` 없이 끝난 스트림은 다시 보내기 버튼으로 보여 줍니다.
- **출처 칩**: `제목 · MM/DD`로 보여 주고 누르면 `/tils/{postId}`로 갑니다. 글이 지워졌으면(404) "삭제된 글"로 표시하고 누를 수 없습니다.
- **마크다운**: `MarkdownView`가 `react-markdown`의 `skipHtml`과 `remark-gfm`(표·체크박스·취소선)으로 보여 줍니다. 상세·미리보기에서 체크박스를 누르면 본문의 `[ ]`·`[x]`가 바뀝니다. `dangerouslySetInnerHTML`은 쓰지 않습니다.

## 화면 문구

| 화면 | 문구 |
| --- | --- |
| 목록 색인 상태 | "튜터 반영 중"(`indexed: false`) / "반영 완료"(`indexed: true`) |
| 빈 목록 | "새 TIL을 작성해보세요" / 검색 결과가 없으면 "검색 결과가 없습니다." |
| 작성 폼 아래 | "n / 20,000자 · 저장한 TIL은 학습 튜터가 찾아볼 수 있어요." |
| 채팅 빈 화면 | "무엇을 공부해 볼까요? 내 TIL을 바탕으로 궁금한 내용을 물어보세요." |
| 403 / 404 | "볼 수 없는 글입니다." / "글을 찾을 수 없습니다." |
| 튜터 429 / 5xx | "질문이 몰려 잠시 후 다시 시도해 주세요." / "튜터가 지금 답할 수 없어요. 잠시 후 다시 시도해 주세요." |

## 실행 검증 기록

```bash
cd frontend
npm ci
npm run dev                    # http://localhost:3000
npm run lint && npm run build  # PR 전
```

- [ ] 로그인하지 않고 `/tils`, `/chat`, `/mypage`에 들어가면 `/login`으로 간다. 로그인 만료(401) 때도 로그인 화면으로 간다.
- [ ] 목록의 과목·검색어·페이지가 새로고침 뒤에도 유지되고, 빈 목록·오류·다시 시도가 보인다.
- [ ] 튜터 답의 출처 칩이 상세로 이어지고, 지운 글은 "삭제된 글"로 보인다.
- [ ] 예시 데이터 없이 실제 Spring·AI 서비스로 로그인 → 목록 → 질문 순서를 확인한다.
