# 2. 시스템 아키텍처 설계서

[README](../README.md) · [강사 템플릿](https://github.com/inspirecamp7/Project_Guide/blob/main/0.%EA%B0%9C%EB%B0%9C%EC%82%B0%EC%B6%9C%EB%AC%BC%EB%AC%B8%EC%84%9C%ED%85%9C%ED%94%8C%EB%A6%BF/2.%EC%8B%9C%EC%8A%A4%ED%85%9C%EC%95%84%ED%82%A4%ED%85%8D%EC%B3%90%EC%84%A4%EA%B3%84%EC%84%9C.md) · **설계 초안** · A · D

## 구성도

```mermaid
flowchart LR
    UI["Next.js · 3000"] -->|REST + JWT| API
    subgraph BE["Spring Boot · 8080"]
        API["Security / Controller"] --> S["업무 Service"]
        API --> AI["Spring AI ChatClient"]
        AI --> T["출석 조회 Tool"]
        T --> S
        AI --> R["검색 Advisor"]
        I["운영 규칙 적재"] --> V["PgVectorStore"]
        R --> V
    end
    S -->|JPA| M[("MariaDB · 3306")]
    V --> P[("PGvector · 5432")]
    AI -->|채팅| O["OpenAI"]
    V -->|임베딩| O
```

## 선택한 구성과 이유

- **화면**은 Next.js App Router를 제안합니다. 인증 상태와 API 호출을 공유하고, 브라우저는 Spring Boot에만 업무 요청을 보냅니다.
- **서버**는 Java 17, Spring Boot 4.0.x, Security 7.x, JPA, Validation, jjwt 0.12.7 기반입니다. Spring AI 2.0.3은 같은 서버의 `ai/`에 두어 로그인 정보와 업무 서비스를 재사용합니다.
- **저장소**는 변경이 잦은 회원·출석 데이터와 검색용 규칙 문서를 분리합니다. 출석을 다시 입력해도 문서를 재적재할 필요가 없습니다.

## 요청별 데이터 흐름

| 상황 | 처리 순서 | 경계와 확인 방법 |
| --- | --- | --- |
| 출석 등록 | 상세 화면 → JWT 확인 → 참여 관계 조회 → 출석 저장 → 화면 갱신 | 회원 ID는 서버에서 결정, 같은 회차는 한 번만 기록 |
| 문서 적재 | 팀 작성 규칙 → Reader → Splitter → 임베딩 → PGvector | 로컬 초기화 작업으로 실행, 출처·컬렉션·버전 기록 |
| 규칙 질문 | 챗봇 → 검색 필터 → 관련 문단 → ChatClient → 답변과 출처 | 검색 근거가 없으면 모른다고 응답 |
| 내 기록 질문 | 챗봇 → ChatClient → @Tool → 출석 Service → MariaDB → 답변 | Tool이 로그인 사용자를 다시 확인, 본인 기록만 요약 |

## 접근 정책

가입·로그인 외 업무 API는 인증을 요구합니다. CORS 허용 Origin은 로컬 화면 `http://localhost:3000`으로 한정합니다. 브라우저에 모델 키나 DB 접속 정보를 전달하지 않습니다. 공개 운영 규칙만 벡터화하고, 조회 도구는 필요한 집계값만 모델에 전달합니다. 오류에는 내부 예외나 토큰을 포함하지 않습니다.
