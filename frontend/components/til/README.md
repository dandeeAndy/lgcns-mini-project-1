# FE2 TIL 화면

실제 프로젝트의 `frontend/`에 구현했습니다. Figma의 공통 앱 레이아웃, 최종 폰트 수정 목록, 상세, 작성·수정, 삭제 확인 창이 기준입니다. 목록 초안은 별도 라우트로 만들지 않았습니다.

## 구현 범위

- `/tils`: 과목 필터, 300ms 검색 지연, URL 쿼리 유지, 10개 단위 API 조회, 페이지 이동, 로딩·빈 결과·오류 상태
- `/tils/[id]`: 상세와 마크다운, 수정 이동, 삭제 확인 모달 및 삭제 오류 표시
- `/tils/new`, `/tils/[id]/edit`: 빈 작성 폼·수정 데이터 로드, 제목·본문·과목·날짜 검증, 마크다운 미리보기, 글자 수, 취소 확인, 중복 저장 방지
- 공통: 헤더와 현재 메뉴, 닉네임·로그아웃 콜백, 과목 배지, 마크다운, 접근성 있는 네이티브 dialog

목록 카드는 높이 72px, 날짜 11.5px, 배지 11px, 색인 상태 12px, 제목 14px, 미리보기 11.5px입니다. 912px 화면 기준 헤더 56px, 바깥 여백 26px/22px, 흰 카드 최소 높이 490px입니다. 실제 API가 반환하는 10개 목록이나 긴 글은 화면을 세로로 늘려 잘리지 않게 합니다.

## FE1 연결

사용자 요청에 따라 Next.js 초기 설정, package.json, 루트 레이아웃, 인증과 API 클라이언트는 생성하지 않았습니다. 현재 프로젝트에는 node_modules도 없어 AGENTS.md가 지정한 `frontend/node_modules/next/dist/docs/`를 확인하거나 lint/build를 실행할 수 없었습니다. FE1이 Next.js를 설치한 뒤 해당 버전 가이드와 프로젝트 설정으로 검증해야 합니다. 동적 페이지는 비동기 params를 사용합니다.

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

## 통합 후 확인

FE1의 초기 설정과 API 연결 뒤 `npm run lint`, `npm run build`를 실행합니다. 실제 계정으로 검색/필터/페이지 새로고침 유지, 새 글 저장과 수정, 삭제 취소/확정, 403/404, 폼 오류, 좁은 화면을 확인해야 합니다. 현재는 의존성 설치·실행·브라우저 비교와 실제 API CRUD는 검증하지 못했습니다.
