# FE2 TIL 화면

실제 프로젝트의 `frontend/`에 구현했습니다. 12월 16일 Figma의 공통 앱 레이아웃, 최종 목록, 상세, 좌우 분할 작성·수정, 삭제 확인 창이 기준입니다. 빈칸과 검증 오류는 별도 라우트가 아니라 같은 폼의 상태로 동작합니다.

## 구현 범위

`common/`에는 공통 버튼·헤더·레이아웃·배지·확인 창·마크다운을 둡니다. TIL 컴포넌트는 아래처럼 기능별로 나눴습니다.

```text
til/
├─ list/       # TilList, TilCard, TilFilterBar, TilPagination
├─ detail/     # TilDetail
├─ form/       # TilForm, formValidation
├─ TilProvider.tsx
├─ TilShell.tsx
├─ types.ts
├─ til.module.css
└─ README.md
```

`TilList`가 조회·검색 지연·URL 상태를 관리하고 하위 부품에는 데이터와 이벤트 콜백만 전달합니다. `AppLayout`은 화면 배치, `AppHeader`는 상단 탐색을 담당합니다. 확인 창·상세·폼의 기본 동작 버튼은 공통 `Button`을 사용합니다. 테스트 파일과 실행 스크립트는 사용자 요청으로 제거했으며, 실제 폼 입력 검증 함수는 `form/formValidation.ts`에 유지합니다.

- `/tils`: 과목 필터, 300ms 검색 지연, URL 쿼리 유지, 10개 단위 API 조회, 페이지 이동, 로딩·빈 결과·오류 상태
- `/tils/[id]`: 상세와 마크다운, 수정 이동, 삭제 확인 모달 및 삭제 오류 표시
- `/tils/new`, `/tils/[id]/edit`: 빈 작성 폼·수정 데이터 로드, 제목·본문·과목·날짜 검증, 마크다운 미리보기, 글자 수, 취소 확인, 중복 저장 방지
- 공통: 헤더와 현재 메뉴, 닉네임·로그아웃 콜백, 과목 배지, 마크다운, 접근성 있는 네이티브 dialog

목록 카드는 최소 높이 72px, 과목·날짜 글자 11px, 제목 13px, 본문 요약 10px, 상태 12px입니다. 목록의 배지·날짜는 높이 15px이며 공통 배지 기본 높이는 20px, 좌우 여백은 8px입니다. 상태 문구는 `튜터 반영 중 / 반영 완료`입니다. 필터 결과가 적어도 목록 영역은 최소 318px로 유지하며, 빈 목록은 테두리 있는 안내 상자와 가운데 페이지 1을 표시합니다.

912px 화면 기준 헤더 56px, 바깥 여백 26px/22px, 흰 카드 최소 높이 490px이며 외곽 그림자는 없습니다. 실제 API가 반환하는 10개 목록이나 긴 글은 화면을 세로로 늘려 잘리지 않게 합니다. 상세는 왼쪽 정렬이며 수정 날짜는 표시하지 않습니다. 삭제 확인 창은 이 상세 위에 표시합니다.

작성·수정 화면은 같은 높이 237px의 작성/미리보기 상자를 동시에 표시합니다. 제목·과목·날짜의 간격은 11px이며 과목·날짜 너비는 150px, 제목은 남은 너비를 채웁니다. 각 필드의 라벨·값은 자기 상자 기준으로 정렬하고 과목 화살표는 18px입니다. 편집 라벨과 상자 사이 간격은 5px, 밑줄은 없습니다. 푸터는 너비를 채우며 버튼 사이 간격은 8px, 높이는 36px, 아래 여백은 카드 내부 기준 25px입니다. 좁은 화면에서는 편집 칸이 위아래로 배치됩니다.

새 글은 날짜를 포함해 빈 폼으로 시작합니다. 저장 시 빈 필드는 `제목을 입력하세요!`, `과목을 선택하세요!`, `학습 날짜를 입력하세요!`, `TIL을 작성하세요!`로 안내하고 API 호출을 막습니다. 첫 오류 필드에 초점을 옮기며 입력 후 유효해지면 해당 오류를 지웁니다. 메타 필드 경고 공간은 항상 확보해 편집 칸이 내려가지 않도록 했습니다. 본문 오류는 작성 시작점에 표시합니다. 하단 문구는 `저장한 TIL은 학습 튜터가 찾아볼 수 있어요.`입니다.

## FE1 연결

모든 입력란이 비어 있는 상태에서 저장하면 제목에만 `제목을 입력하세요!`를 표시합니다. 이때 과목·날짜·본문은 기본 테두리와 안내 문구를 유지하며 저장 요청은 보내지 않습니다. 일부 값을 입력한 경우에는 기존 필드별 검증을 적용합니다.

### 로컬 실행

`frontend/`에서 `npm run dev`를 실행한 뒤 `http://localhost:3000/tils`에 접속합니다. 공통 레이아웃은 유지하며, FE1의 인증 및 API를 `TilProvider`에 연결하기 전에는 연결 안내를 표시합니다. 디자인 확인용 예시 데이터와 개발용 Provider는 제거했습니다. 작성 화면의 마크다운 미리보기는 실제 화면 기능으로 유지합니다.

루트 레이아웃과 전역 기본 스타일, ESLint 및 Next.js 실행 설정은 유지합니다. 글꼴 파일은 포함하지 않아 설치된 대체 글꼴로 표시될 수 있습니다.

수업 프로젝트와 같은 Next.js 16.4.3 / React 19.3.0을 설치했습니다. 설치된 `node_modules/next/dist/docs/`의 프로젝트 구조·CSS 가이드를 확인했습니다. 동적 페이지는 비동기 params를 사용합니다. 인증과 API 클라이언트, 루트 레이아웃 연결은 FE1과 통합해야 합니다.

필요 의존성은 Next.js(App Router), React, TypeScript, react-markdown입니다. CSS Modules를 사용하며 Tailwind는 필요하지 않습니다. FE1의 전역 CSS에서 `body { margin: 0; }`을 설정하고, Outfit·Inter·Noto Sans KR·Roboto Mono 글꼴을 로드해 주세요. 미로딩 환경에서는 대체 글꼴로 표시됩니다.

FE1의 인증된 화면 경계에서 아래처럼 감싸 주세요. 반드시 인증 확인 뒤 렌더링하고, 미인증 및 401 응답은 FE1의 인증 처리에서 토큰 정리와 `/login` 이동을 수행합니다. 공통 컴포넌트는 토큰이나 API를 다루지 않습니다.

```tsx
<TilProvider api={tilGateway} nickname={member.nickname} onLogout={logout}>
  {children}
</TilProvider>
```

`TilProvider`와 `TilGateway`는 각각 같은 폴더의 `TilProvider.tsx`, `types.ts`에 있습니다. Provider 미연결 상태에서는 연결 안내만 표시합니다. API 대신 예시 데이터로 저장에 성공한 것처럼 표시하는 로직은 없습니다.

Gateway 구현은 FE1의 `lib/api`에 둡니다. 정상 응답의 `data`를 풀어서 아래 형태로 전달합니다.

| Gateway | 백엔드 연결 |
| --- | --- |
| categories() | GET /api/categories → Category[] |
| list({categoryId,q,page,size}) | GET /api/tils → {content,totalElements,totalPages}, page는 0부터 |
| detail(id) | GET /api/tils/{id} → TilPost |
| create(input) | POST /api/tils → 저장된 TilPost |
| update(id,input) | PUT /api/tils/{id} → 저장된 TilPost |
| remove(id) | DELETE /api/tils/{id} → void |

`TilPost`에는 `category: {id,name}`, `content`, `indexed` 등이 필요합니다. 서버가 `body`, `categoryName`, `indexedAt` 등 다른 필드명을 쓰면 Gateway에서 변환합니다. 아직 TIL API가 없어 현재 서버 응답 형식으로 확인된 계약은 아닙니다. 문서 `docs/api.md`에는 과거 스터디 API가 남아 있어 TIL 기획서를 기준으로 연결 지점을 정의했습니다.

오류는 `{status, errors?: Record<string,string>}` 형태로 throw하면 상태별 안내와 폼 오류를 표시합니다. errors의 키는 title, content, categoryId, studyDate입니다.

## 확인 결과와 통합 후 점검

폴더 이동과 import 경로 수정 후 `frontend/`에서 `npm run build`가 통과했습니다. Next.js 컴파일, TypeScript 검사, 페이지 생성이 완료됐습니다. 빌드가 생성한 `tsconfig.json`과 `next-env.d.ts`는 실행 설정으로 유지합니다.

`npm run lint`와 `npm run build`가 모두 통과했습니다. `next.config.mjs`에서 Turbopack root를 frontend로 지정했습니다. 브라우저는 샌드박스 개발 서버 연결에 실패했고 로컬 서버 실행 권한이 허용되지 않아 시각 비교는 완료하지 못했습니다. FE1의 API 연결 뒤 실제 계정으로 검색/필터/페이지 새로고침 유지, 새 글 저장과 수정, 삭제 취소/확정, 403/404, 폼 오류, 좁은 화면을 확인해야 합니다.
