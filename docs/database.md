# 3. 데이터베이스 설계서

[README](../README.md) · [강사 템플릿](https://github.com/inspirecamp7/Project_Guide/blob/main/0.%EA%B0%9C%EB%B0%9C%EC%82%B0%EC%B6%9C%EB%AC%BC%EB%AC%B8%EC%84%9C%ED%85%9C%ED%94%8C%EB%A6%BF/3.%20%EB%8D%B0%EC%9D%B4%ED%84%B0%EB%B2%A0%EC%9D%B4%EC%8A%A4%20%EC%84%A4%EA%B3%84%EC%84%9C.md) · **설계 초안** · B · C, A와 D 검토

## 관계형 모델 · MariaDB / appdb

```mermaid
erDiagram
    USERS ||--o{ STUDIES : owns
    USERS ||--o{ MEMBERSHIPS : joins
    STUDIES ||--|{ MEMBERSHIPS : includes
    STUDIES ||--o{ MEETINGS : schedules
    MEETINGS ||--o{ ATTENDANCES : records
    MEMBERSHIPS ||--o{ ATTENDANCES : marks
```

각 테이블의 `id`는 BIGINT 기본 키입니다. 필드는 별도 표기가 없으면 필수이며 시간은 한국 시각을 기준으로 표시합니다.

| 엔티티 / 테이블 | 주요 열 | 제약과 인덱스 |
| --- | --- | --- |
| User / users | email VARCHAR(120), password_hash VARCHAR(100), nickname VARCHAR(30) | email UNIQUE, 해시만 저장 |
| Study / studies | owner_id FK → users, title VARCHAR(80), created_at DATETIME | 목록 정렬용 (created_at, id) |
| Membership / memberships | study_id FK → studies, user_id FK → users | UNIQUE(study_id, user_id), 내 참여 목록용 user_id 인덱스 |
| Meeting / meetings | study_id FK → studies, starts_at DATETIME | UNIQUE(study_id, starts_at) |
| Attendance / attendances | meeting_id FK → meetings, membership_id FK → memberships, marked_at DATETIME | UNIQUE(meeting_id, membership_id), 회원별 집계용 membership_id 인덱스 |

### JPA 관계와 변경 규칙

- 외래 키가 있는 엔티티가 `@ManyToOne(fetch = LAZY)` 관계의 주인입니다. 목록은 DTO 조회로 구성해 행마다 추가 조회가 발생하는지 검사합니다.
- 스터디 등록 시 운영자의 참여 행도 같은 트랜잭션에 만듭니다. 운영자 외 참여자나 일정이 남아 있으면 삭제를 거절합니다. 삭제 가능한 경우 운영자 참여 행부터 지웁니다.
- 출석은 서버가 회차의 스터디와 로그인 회원에 맞는 참여 행을 조회해 저장합니다. 다른 스터디의 참여 번호를 요청에서 받지 않습니다.

## 벡터 저장소 · PostgreSQL / vectordb

`vector_store`에는 규칙 문단과 1536차원 벡터, 메타데이터만 저장합니다. `collection=study_rules`와 문서 버전으로 필터링하고 `source`와 `section`을 출처로 반환합니다. 검색은 HNSW와 코사인 거리를 제안합니다. 개인 출석 정보는 [Tool](ai.md)에서 조회합니다.

## 통합 테스트용 가상 데이터

운영자와 멤버 두 명이 같은 스터디에 가입한 상태에서 회차 2개를 만듭니다. 멤버 가는 1회, 나는 0회 출석한 상태로 시작합니다. 가가 두 번째 회차에 출석하면 가의 횟수만 2로 변경돼야 합니다. 목록은 페이지 크기보다 한 건 더 준비해 마지막 페이지도 확인합니다.
