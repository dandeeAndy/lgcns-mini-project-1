# 5. Backend 개발 명세서

[README](../README.md) · [강사 템플릿](https://github.com/inspirecamp7/Project_Guide/blob/main/0.%EA%B0%9C%EB%B0%9C%EC%82%B0%EC%B6%9C%EB%AC%BC%EB%AC%B8%EC%84%9C%ED%85%9C%ED%94%8C%EB%A6%BF/5.%20Backend%EA%B0%9C%EB%B0%9C%EB%AA%85%EC%84%B8%EC%84%9C.md) · **설계 초안** · A · B · C

## 서버 구조 제안

Java 17 · Spring Boot 4.0.x · Maven · Spring Data JPA · Validation · Security 7.x · jjwt 0.12.7 · Spring AI 2.0.3

| 담당 | 패키지와 주요 클래스 | 책임과 확인할 테스트 |
| --- | --- | --- |
| A | config, security, auth · DataSourceConfig, SecurityConfig, AuthService | 가입 시 BCrypt 해시, JWT 발급·검증, 미인증 401, CORS |
| B | study · StudyController, StudyService, StudyRepository, MembershipRepository | 운영자 CRUD, 참여 중복 409, Pageable 정렬·페이지 경계 |
| C | meeting · MeetingController, AttendanceService, AttendanceRepository | 스터디 참여 확인, 중복 출석 방지, 계정별 집계 |
| C · D | ai · AttendanceTools, ChatService, RuleIndexer | 로그인 정보로 Tool 조회, 문서 검색과 모델 호출, 잘못된 질문 차단 |

`backend/src/main/java` 아래에 패키지를 구성합니다. Controller가 요청 DTO를 검증하고 Service가 권한과 트랜잭션을 관리합니다. Repository에서 조회한 결과는 응답 DTO로 변환합니다. [엔티티와 관계](database.md) · [계약과 상태 코드](api.md)

## 설정과 인증

1. `pom.xml`에는 Web, JPA, Validation, Security, MariaDB 드라이버, jjwt와 [AI 의존성](ai.md)을 포함합니다.
2. `spring.datasource`는 MariaDB `appdb`를 가리키는 기본 DataSource로, `vector.datasource`는 PostgreSQL `vectordb` 전용으로 구성합니다. 두 번째 연결을 명시해 JdbcTemplate과 PgVectorStore를 생성합니다. 강사 가이드 2.7절의 빈 이름과 반환 형식을 확인합니다.
3. 가입과 로그인만 공개하고 업무 요청은 SecurityFilterChain에서 JWT를 검증합니다. 운영자 여부와 본인 여부는 Service와 Tool에서 검사합니다.
4. 요청 DTO에 `@Valid`, `@NotBlank`, `@Size`를 적용합니다. `@RestControllerAdvice`와 보안 오류 응답 형식을 맞추고 내부 경로, 쿼리, 스택 트레이스를 응답에서 제외합니다.
5. 목록은 `Pageable`로 기본 10개씩 생성일 내림차순으로 조회합니다. 동률이면 ID 내림차순으로 정렬합니다.

## 실행 검증 기록

초기 코드가 들어오면 [실행 준비](../README.md#실행-준비)에 실제 명령과 활성 프로필을 추가합니다. 별도 PC에서 아래 항목을 확인하고 PR에 결과를 기록합니다.

- [ ] DB 두 개 연결 후 기동, 가입·로그인, 토큰 없는 요청과 만료 토큰 거부
- [ ] 운영자 외 수정·삭제 실패, 미가입자 출석 실패, 중복 출석 방지
- [ ] 목록 마지막 페이지와 빈 목록, 잘못된 질문에서 모델 미호출, 외부 오류 응답 확인
