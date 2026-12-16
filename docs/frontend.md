# 6. Frontend 개발 명세서

[README](../README.md) · [강사 템플릿](https://github.com/inspirecamp7/Project_Guide/blob/main/0.%EA%B0%9C%EB%B0%9C%EC%82%B0%EC%B6%9C%EB%AC%BC%EB%AC%B8%EC%84%9C%ED%85%9C%ED%94%8C%EB%A6%BF/6.%20Frontend%EA%B0%9C%EB%B0%9C%EB%AA%85%EC%84%B8%EC%84%9C.md) · **설계 초안** · E · F

## 화면 6개와 연동

Next.js App Router와 TypeScript를 제안합니다. `frontend/app`에는 라우트, `components`에는 공유 UI, `lib`에는 API 요청과 인증 처리를 둡니다. 로컬 화면은 `http://localhost:3000`, 서버 기준 주소는 `http://localhost:8080/api`입니다.

| 담당 | 화면 | 경로 | 연동과 완료 조건 |
| --- | --- | --- | --- |
| E | 회원가입 | `/signup` | 가입 성공 후 로그인으로 이동, 중복 아이디·이메일 표시 |
| E | 로그인 | `/login` | 성공 시 목록으로 이동, 실패 시 입력을 다시 받음 |
| E | 스터디 목록 | `/studies` | 페이징, 빈 목록, 가입 버튼과 참여 상태 갱신 |
| F | 스터디 상세 | `/studies/[id]` | 참여자 일정·내 출석 표시, 운영자 일정 추가·수정 화면 이동·스터디 삭제 |
| F | 스터디 등록·수정 | `/studies/form` | id 쿼리가 있으면 기존 제목 로드, 저장 후 상세로 이동 |
| F | AI 도우미 | `/chat` | 질문, 로딩, 답변, 출처, 실패와 재시도 표시 |

## 상태와 컴포넌트

- E는 공통 요청 함수, 인증 상태, 보호 화면, 페이지 이동을 맡습니다. 토큰은 메모리에 두고 새로고침이나 만료 시 다시 로그인하는 방식으로 시작합니다. 로그아웃할 때 대화와 사용자별 조회 결과도 비웁니다.
- F는 StudyForm, MeetingList, AttendanceButton, ChatPanel, SourceList를 맡습니다. 서버가 보낸 `joined`와 `isOwner`에 따라 가능한 동작을 표시합니다. 최종 권한은 서버가 검사합니다.
- 요청 중에는 같은 버튼의 중복 클릭을 막습니다. 채팅에서 공백·500자 초과를 안내하고 실패하면 질문을 보존합니다. 출처가 없으면 출처 영역을 숨깁니다.
- [API 예시](api.md)로 먼저 화면을 만들고 12월 17일 실제 서버로 교체합니다. 가입 → 로그인 → 목록 → 출석 → AI 답변 순서로 좁은 화면에서도 확인합니다.

## 실행 검증 기록

- [ ] Node와 패키지 매니저 버전, 설치·개발·빌드 명령을 [README](../README.md#실행-준비)에 추가
- [ ] 보호 경로 직접 진입, 401, 빈 목록, 네트워크 오류와 재시도 확인
- [ ] 테스트 응답 제거 후 브라우저에서 실제 API를 호출한 결과 첨부
