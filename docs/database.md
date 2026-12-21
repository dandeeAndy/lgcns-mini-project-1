# 3. 데이터베이스 설계서

[README](../README.md) · 12/20 `develop` 기준(#44까지) · BE1 · BE2 · AI · 제출용 정리본은 [3. 데이터베이스 설계서](../%EC%82%B0%EC%B6%9C%EB%AC%BC/3.%20%EB%8D%B0%EC%9D%B4%ED%84%B0%EB%B2%A0%EC%9D%B4%EC%8A%A4%20%EC%84%A4%EA%B3%84%EC%84%9C.md)

DB는 두 개입니다. **MariaDB `til_db`**는 Spring이 JPA로 쓰고, AI 서비스의 기록 조회 Tool은 SELECT 권한만 있는 계정으로 읽습니다. **PGvector `vectordb`**는 AI 서비스만 씁니다. 테이블은 엔티티를 보고 Hibernate가 만듭니다(`ddl-auto=update`).

## ERD · MariaDB / til_db

```mermaid
erDiagram
    MEMBER ||--o{ TIL_POST : writes
    CATEGORY ||--o{ TIL_POST : classifies
    MEMBER ||--o{ CHAT_ROOM : owns
    CHAT_ROOM ||--o{ CHAT_MESSAGE : contains
    MEMBER ||--o{ CHAT_MESSAGE : asks
    MEMBER ||--o{ PASSWORD_RESET_KEY : requests
```

모든 관계는 FK를 가진 N쪽에서만 거는 단방향 `@ManyToOne(fetch = LAZY)`입니다. 1쪽 엔티티에는 목록 필드를 두지 않습니다. 각 테이블의 PK는 `{테이블}_id` BIGINT AUTO_INCREMENT입니다.

## 공통 테이블

### member · 회원 (BE1)

| 컬럼 | 타입 | 제약 | 설명 |
| --- | --- | --- | --- |
| member_id | BIGINT | PK | |
| username | VARCHAR(20) | NOT NULL, UNIQUE | 로그인 아이디. 영문 소문자·숫자·`_` 1~20자, 소문자로 저장 |
| email | VARCHAR(100) | NOT NULL, UNIQUE | 소문자로 저장 |
| password | VARCHAR(100) | NOT NULL | BCrypt 해시. 원래 비밀번호는 저장하지 않음 |
| nickname | VARCHAR(20) | NOT NULL | 2~20자. 중복 검사는 서비스에서 대소문자를 무시하고 함 |
| role | VARCHAR(20) | NOT NULL | `ROLE_USER` |
| created_at | DATETIME | NOT NULL | 가입 시각 |

### category · 과목 (BE1)

| 컬럼 | 타입 | 제약 | 설명 |
| --- | --- | --- | --- |
| category_id | BIGINT | PK | |
| name | VARCHAR(30) | NOT NULL, UNIQUE | Java, Spring, DB, Frontend, AI |
| sort_order | INT | NOT NULL | 화면 칩 순서 |

서버가 뜰 때 `category` 테이블이 비어 있으면 `CategoryInitializer`가 과목 5개를 넣습니다. 이미 있으면 아무것도 하지 않습니다.

### password_reset_key · 비밀번호 재설정 보안키 (BE1)

| 컬럼 | 타입 | 제약 | 설명 |
| --- | --- | --- | --- |
| password_reset_key_id | BIGINT | PK | |
| member_id | BIGINT | FK → member, NOT NULL | |
| key_hash | VARCHAR(64) | NOT NULL, UNIQUE | 보안키 원문이 아니라 해시만 저장 |
| expires_at | DATETIME | NOT NULL | 발급 후 30분 |
| used_at | DATETIME | NULL | 쓴 시각. 한 번 쓰면 다시 못 씀 |
| created_at | DATETIME | NOT NULL | |

## 업무 테이블

### til_post · TIL 글 (BE2)

| 컬럼 | 타입 | 제약 | 설명 |
| --- | --- | --- | --- |
| til_post_id | BIGINT | PK | |
| member_id | BIGINT | FK → member, NOT NULL | 작성자. 모든 조회의 기준 |
| category_id | BIGINT | FK → category, NOT NULL | 과목 |
| title | VARCHAR(100) | NOT NULL | 1~100자, 앞뒤 공백을 빼고 저장 |
| content | MEDIUMTEXT (`@Lob`, `columnDefinition`) | NOT NULL | 마크다운 본문 1~20,000자. 타입을 비우면 TINYTEXT(255바이트)가 되어 한글 약 85자에서 저장이 실패함 |
| study_date | DATE | NOT NULL | 학습 날짜. 오늘 이후 날짜는 안 됨 |
| indexed_at | DATETIME | NULL | 색인이 끝난 시각. NULL이면 색인 전이거나 실패한 글 |
| created_at | DATETIME | NOT NULL | 작성 시각(`@CreationTimestamp`) |
| updated_at | DATETIME | NULL | 수정 시각. NULL이면 수정한 적 없음 |

- 인덱스 `idx_til_post_member_study_date (member_id, study_date)`: "내 글을 학습 날짜순으로" 조회가 가장 많아서 둡니다.
- 목록은 `member_id`로 거르고 `study_date DESC, til_post_id DESC`로 정렬합니다. 과목 이름이 필요하므로 `JOIN FETCH category`로 한 번에 읽습니다(N+1 방지).
- 수정은 엔티티의 `update()` 한 곳에서만 하며, 이때 `indexed_at`을 비웁니다. 색인 API가 204를 돌려주면 `indexed_at`만 따로 UPDATE합니다.
- AI 서비스의 기록 조회 Tool(#28)은 이 표와 `category`를 읽기 전용 계정으로 조회합니다. 회원 조건은 항상 `member_id`이고, 과목 이름은 `category.name`입니다.

### chat_room · 대화방 (BE1)

| 컬럼 | 타입 | 제약 | 설명 |
| --- | --- | --- | --- |
| chat_room_id | BIGINT | PK | |
| member_id | BIGINT | FK → member, NOT NULL | 방 주인 |
| title | VARCHAR(50) | NOT NULL | 첫 질문 앞 30자. 목록에 보이는 이름 |
| last_message_at | DATETIME | NOT NULL | 목록을 최근 대화 순으로 정렬 |
| created_at | DATETIME | NOT NULL | |

- 인덱스 `idx_chat_room_member_last (member_id, last_message_at)`.

### chat_message · 대화 기록 (BE1)

| 컬럼 | 타입 | 제약 | 설명 |
| --- | --- | --- | --- |
| chat_message_id | BIGINT | PK | |
| member_id | BIGINT | FK → member, NOT NULL | |
| chat_room_id | BIGINT | FK → chat_room, NOT NULL | |
| role | VARCHAR(20) | NOT NULL | `USER`(질문) / `ASSISTANT`(튜터 답) |
| content | TEXT | NOT NULL | 질문은 500자까지, 답은 더 길 수 있음 |
| sources | TEXT | NULL | 출처 배열을 JSON 문자열로 저장 `[{postId, title, studyDate}]` |
| tool_name | VARCHAR(50) | NULL | Tool 태그 이름을 둘 칸. AI 서비스가 쓴 Tool을 알려 주지 않아 지금은 늘 NULL |
| created_at | DATETIME | NOT NULL | |

- 인덱스 `idx_chat_message_room_created (chat_room_id, created_at)`.
- 출처는 `til_post`와 FK로 묶지 않습니다. 글을 지워도 대화 기록은 남고, 화면이 그 출처를 "삭제된 글"로 보여 줍니다.
- FK에 Cascade가 없어서 회원 탈퇴 때는 `MemberWithdrawalService`가 자식 테이블부터 직접 지웁니다(chat_message → chat_room → password_reset_key → til_post → member). PGvector 조각은 글마다 색인 삭제 API로 지웁니다(#33).

## Vector DB · PGvector / vectordb (AI)

AI 서비스(#20)가 쓰는 조각 표입니다. 표 이름은 `VECTOR_TABLE_NAME`(기본 `til_chunk`)입니다.

| 열 | 타입 | 설명 |
| --- | --- | --- |
| (조각 id) | UUID | LangChain `PGVectorStore` 기본 열 |
| (본문) | TEXT | 조각 본문. 앞에 `[제목 / 날짜]`가 붙음 |
| embedding | vector(1536) | `text-embedding-3-small` 임베딩 |
| member_id | BIGINT NOT NULL | 검색 필터. 검색은 항상 이 값으로 거름 |
| post_id | BIGINT NOT NULL | 색인 삭제·교체 필터 |
| (메타데이터 JSON) | JSON | `title`, `study_date`, `category` |

- 메타데이터는 다섯 개(`member_id`, `post_id`, `title`, `study_date`, `category`)이고, 필터에 쓰는 `member_id`·`post_id`는 `metadata_columns`로 만든 별도 컬럼에 둡니다.
- 거리는 코사인 거리이고, 점수(1 − 거리)가 기준(`RETRIEVAL_SCORE_THRESHOLD`, 기본 0.3) 이상인 조각만 k개(`RETRIEVAL_K`, 기본 4)까지 씁니다.
- 같은 `post_id`로 다시 색인하면 예전 조각을 지우고 새 조각을 넣습니다. 글을 지우면 `post_id`로 그 글의 조각을 모두 지웁니다.

## 통합 테스트용 데이터

- Spring 테스트는 H2 메모리 DB(`application-test.properties`, `create-drop`)를 씁니다. 회원 두 명(나, 남)과 과목 두 개를 만들고, 내 글·남의 글을 섞어 목록·필터·검색·403을 확인합니다.
- AI 시연용 글은 `ai/scripts/seed_tils.py`가 색인 API로 넣습니다. Spring 번호와 겹치지 않게 글·회원 번호를 900000번대로 씁니다.
- 시연용 TIL에서는 실명·연락처·토큰·비밀번호를 지우고 넣습니다.
