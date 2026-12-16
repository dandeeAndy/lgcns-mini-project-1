<div align="center">

# LG CNS AM Inspire Camp 7기 · 미니 프로젝트 1

**6인 개발 계획 | 2026.12.15(화) ~ 12.21(월) | 개발 4.5일 · 발표 25분**

[첫 회의와 역할 배정](docs/kickoff.md) · [API 계약](docs/api.md) · [챗봇 검증 질문](docs/ai.md) · [발표·제출 점검표](docs/presentation.md)

</div>

> **기획 단계** · 주제와 팀원은 아직 확정 전입니다. 아래는 **스터디 일정·출석 관리와 AI 운영 도우미**를 가정한 6인 분담안입니다. 현재 저장소에는 설계 문서와 협업 양식이 있으며 실행 코드는 준비 전입니다.

## 무엇을 만들까요?

스터디원이 일정과 출석을 한곳에서 관리하고, 챗봇 한 곳에서 **“출석 버튼을 두 번 누르면 어떻게 돼?”**와 **“나는 이번에 몇 번 출석했어?”**에 대한 답을 얻습니다. 첫 질문은 운영 규칙에서 근거를 찾고 두 번째 질문은 로그인한 회원의 실제 기록을 조회합니다.

**12월 17일 최소 목표**는 브라우저에서 로그인 → 스터디 목록 조회 → 문서 질문 1건 → 내 데이터 질문 1건까지 끊김 없이 시연하는 것입니다.

## 6명은 어떻게 나눌까요?

| 역할 | 맡을 기능 | 첫 작업 브랜치 예시 | 직접 시연할 결과 |
| --- | --- | --- | --- |
| A · 백엔드 | 회원·JWT·보안, 공통 설정과 DB 연결 | `feature/auth` | 가입 후 로그인, 토큰 없는 요청 차단 |
| B · 백엔드 | 스터디 CRUD, 참여, 목록 페이징 | `feature/studies` | 스터디 생성·참여, 운영자 권한 검증 |
| C · 백엔드·AI | 일정·출석, 내 기록 조회 Tool | `feature/attendance` | 중복 없이 출석하고 내 기록 조회 |
| D · AI | ChatClient, 프롬프트, RAG, Tool 통합 | `feature/assistant` | 문서와 내 데이터 구분, 근거 없는 질문 처리 |
| E · 프론트엔드 | 회원가입·로그인·목록, 인증 상태 | `feature/auth-ui` | 로그인부터 목록에서 스터디 참여까지 |
| F · 프론트엔드 | 상세·등록 및 수정·챗봇 | `feature/study-ui` | 출석 후 챗봇에서 변경된 횟수 확인 |

팀장은 한 명이 겸임합니다. [계획서의 역할표](docs/kickoff.md)에 GitHub 아이디와 부재일을 기록하고 각자 [첫 이슈](https://github.com/dandeeAndy/lgcns-mini-project-2/issues/new?template=feature.md)를 만드세요. A와 D는 첫날 공통 기반을 함께 검증합니다. B·E는 목록, C·F는 출석 예시를 먼저 맞춥니다.

## 필수 범위와 팀 제안

| 영역 | 강사 가이드 기준 | 이 설계의 제안 |
| --- | --- | --- |
| 업무 | 도메인 1개, JPA 엔티티 4~6개, 관계 2개 이상 | 회원·스터디·참여·일정·출석 5개, 관계 6개 |
| 서버 | Java 17, Spring Boot 4.0.x, JPA, REST, 검증·예외, Security 7.x, JWT, 페이징 | Maven, jjwt 0.12.7, 목록 10건씩, 본인·운영자 확인 |
| 화면 | Next.js 또는 React, 화면 5~8개, 라우팅·인증 상태·로딩 | Next.js App Router + TypeScript, [화면 6개](docs/frontend.md) |
| AI | 같은 Spring Boot 내 Spring AI 2.0.3, Chat + RAG + Tool 또는 MCP | 챗봇 1개, OpenAI gpt-4o-mini, 읽기 전용 `@Tool` |
| 저장소 | MariaDB와 PGvector 분리, OpenAI 임베딩 | 로컬 MariaDB, Docker PGvector, text-embedding-3-small 1536차원 |

```text
Next.js (3000) → Spring Boot (8080)
                 ├─ JWT · 업무 API → JPA → MariaDB (3306)
                 └─ Spring AI → ChatClient → OpenAI
                              ├─ 규칙 질문 → PGvector (5432)
                              └─ 내 기록 → @Tool → 로그인 회원의 출석 조회
```

[전체 구성도](docs/design.md) · [데이터 관계도](docs/database.md) · [테스트용 운영 규칙](docs/rules.md)

## 일정과 완료 기준

| 날짜 | 함께 확인할 결과 |
| --- | --- |
| 12/15 화 | 주제와 API 합의. **18시까지** 두 DB 연결, JWT 로그인, CORS·공통 오류, ChatClient 첫 호출, 전원 복제·실행 확인 |
| 12/16 수 | 업무 API와 챗봇을 Postman에서 검증하고 화면의 예시 응답과 대조 |
| 12/17 목 | 로그인 → 목록 → RAG → Tool을 실제 화면에서 시연 |
| 12/18 금 | 질문 10개 전후 비교, 예외와 권한 점검, **오후 기능 동결** |
| 12/21 월 | 오전 새 PC 검증·리허설, 산출물 제출, 14~17시 중 조별 25분 발표 |

## 개발 산출물

아래 문서 7종은 구현 전 초안입니다. 기능을 병합할 때 실제 클래스, API, 실행 결과를 반영합니다.

| 문서 | 주 담당 | 확인할 내용 |
| --- | --- | --- |
| [01 프로젝트 계획서](docs/kickoff.md) | 팀장·전원 | 역할, 부재일, 일정, 기능별 완료 기준 |
| [02 시스템 아키텍처 설계서](docs/design.md) | A·D | Spring AI 위치, DB 분리, 데이터 흐름 |
| [03 데이터베이스 설계서](docs/database.md) | B·C | ERD, 키와 제약, 벡터 메타데이터 |
| [04 API 설계서](docs/api.md) | B 취합·전원 검토 | 인증, 업무, 챗봇의 요청·응답 |
| [05 Backend 개발 명세서](docs/backend.md) | A·B·C | 공통 설정, 인증, 소유권과 예외 |
| [06 Frontend 개발 명세서](docs/frontend.md) | E·F | 페이지, 상태, 로딩·실패 처리 |
| [07 AI 모듈 연동 명세서](docs/ai.md) | D·C | 프롬프트, 검색, Tool, 검증 질문 |

**제출물**은 실행 가능한 저장소 URL과 README, 빈 환경변수 예시, 문서 7종, 발표 자료(PPT 또는 PDF)입니다. [25분 발표 구성](docs/presentation.md)에 시연 순서와 제출 체크리스트를 정리했습니다. 데모 영상은 선택입니다.

## 실행 준비

현재는 아래 명령으로 문서와 환경변수 양식을 받을 수 있습니다.

```bash
git clone https://github.com/dandeeAndy/lgcns-mini-project-2.git
cd lgcns-mini-project-2
```

| 위치 | 용도 |
| --- | --- |
| `docs/` | 계획·설계·개발 명세, 운영 규칙 예시와 발표 점검표 |
| `.github/` | [이슈](https://github.com/dandeeAndy/lgcns-mini-project-2/issues/new/choose)와 [PR 작성 양식](.github/pull_request_template.md) |
| `backend/` (예정) | Maven 프로젝트, Spring Boot와 Spring AI |
| `frontend/` (예정) | Next.js 화면과 API 요청 |

[.env.example](.env.example)은 값이 비어 있는 서버용 양식입니다. 실제 값은 각자 IDE 실행 설정이나 프로세스 환경변수로 주입합니다.

| 키 | 용도 |
| --- | --- |
| `DB_USERNAME`, `DB_PASSWORD` | MariaDB의 appdb 접속 |
| `VECTOR_DB_USERNAME`, `VECTOR_DB_PASSWORD` | PGvector의 vectordb 접속 |
| `JWT_SECRET` | 서버 토큰 서명 |
| `OPENAI_API_KEY` | 서버의 채팅·임베딩 호출 |

초기 코드 PR에는 DB 준비·문서 적재·서버 기동·화면 실행·테스트 명령을 실제로 확인한 뒤 추가합니다. 키, 토큰, 비밀번호는 Git, 스크린샷, 발표 자료, AI 대화에 넣지 않습니다.

## Git 협업 (Git Flow)

기본 브랜치는 `develop`입니다. 기능 브랜치는 `develop`에서 만들고, PR도 `develop`으로 보냅니다. `main`은 제출·발표용이라 기능 동결 뒤 `release` 브랜치를 통해서만 갱신합니다. `main`과 `develop`에는 직접 푸시하지 않습니다.

| 브랜치 | 용도 | 만드는 곳 | PR 대상 |
| --- | --- | --- | --- |
| `main` | 제출·발표용. 항상 실행되는 상태 | - | - |
| `develop` | 기능을 모으는 통합 브랜치(기본 브랜치) | `main` | `main` (release로만) |
| `feature/<설명>` | 기능 하나. 예: `feature/til-crud`, `feature/til-index` | `develop` | `develop` |
| `fix/<설명>` | develop에서 찾은 버그 | `develop` | `develop` |
| `release/<버전>` | 기능 동결 후 제출 준비(문서·버그 수정만) | `develop` | `main`, `develop` |
| `hotfix/<설명>` | 제출 후 긴급 수정 | `main` | `main`, `develop` |

### 기능 작업 순서

```bash
git switch develop
git pull --ff-only origin develop
git switch -c feature/til-crud
# 바꿀 파일을 수정한 뒤
git status
git add 새파일경로        # 새 파일은 경로를 지정해 따로 추가
git add -p                # 기존 파일은 바뀐 부분을 확인하며 추가
git diff --cached
git commit -m "feat: TIL 작성·수정 API"
git push -u origin feature/til-crud
```

- 작업 중에는 `git pull --rebase origin develop`으로 최신 `develop`을 따라갑니다. 이미 push한 내 브랜치를 rebase했다면 `git push --force-with-lease`로 올립니다. 다른 사람과 함께 쓰는 브랜치는 rebase하거나 force push하지 않습니다.
- PR을 열 때 base 브랜치가 `develop`인지 확인합니다. 기본 브랜치가 `develop`이라 기본값을 그대로 두면 됩니다.
- PR 본문에는 PR 양식에 따라 바꾼 기능, 확인 방법(Postman 요청·화면 캡처·실행한 명령), 관련 담당자를 적습니다.
- 리뷰어 1명 이상이 승인하면 `develop`으로 squash merge합니다.

## 평가와 참고 자료

팀 결과물은 백엔드 40점, 프론트엔드 30점, AI 20점, 설계·문서 10점입니다. 최종 평가는 **개인 70%**(기여 30·이해 30·협업 10)와 **팀 30%**입니다. 각자 구현한 코드, 검증 결과와 리뷰 기록을 함께 남깁니다.

[강사 프로젝트 가이드](https://github.com/inspirecamp7/Project_Guide/blob/main/1-1%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B0%80%EC%9D%B4%EB%93%9C.md) · [평가표](https://github.com/inspirecamp7/Project_Guide/blob/main/1-2.%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%ED%8F%89%EA%B0%80%ED%91%9C.md) · [발표 안내](https://github.com/inspirecamp7/Project_Guide/blob/main/2-1.%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8%EB%B0%9C%ED%91%9C_%EC%95%88%EB%82%B4.md) · [공개 자료 전체](https://github.com/inspirecamp7/Project_Guide/tree/main)
