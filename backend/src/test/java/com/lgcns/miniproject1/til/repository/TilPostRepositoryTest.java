package com.lgcns.miniproject1.til.repository;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;

import org.hibernate.Hibernate;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.test.context.ActiveProfiles;

import com.lgcns.miniproject1.category.Category;
import com.lgcns.miniproject1.category.CategoryRepository;
import com.lgcns.miniproject1.member.Member;
import com.lgcns.miniproject1.member.MemberRepository;
import com.lgcns.miniproject1.til.entity.TilPost;

import jakarta.persistence.Column;
import jakarta.persistence.EntityManager;

/**
 * TilPostRepository 테스트
 *  - @DataJpaTest : JPA 관련 빈만 띄우고 H2 를 사용, 각 테스트는 끝나면 롤백된다.
 *    CategoryInitializer(ApplicationRunner)는 뜨지 않으므로 과목을 직접 만든다.
 *
 *   회원  | TIL ( 과목, 학습 날짜 )
 *   ----- | -----------------------------------------------
 *   me    | JPA 연관관계와 N+1 (DB, 12/03)
 *         | Security 필터 체인 (Spring, 12/15)
 *         | 인덱스 정리 (DB, 12/10)
 *   other | 남이 쓴 JPA 글 (DB, 12/14)
 *
 * [ Fetch Join 확인 방법 ]
 *  Hibernate.isInitialized(연관객체) 가 true 이면 조회할 때 함께 로딩된 것이다.
 */
@DataJpaTest
@ActiveProfiles("test")
class TilPostRepositoryTest {

    private static final Sort LATEST = Sort.by(Sort.Direction.DESC, "studyDate", "id");

    @Autowired
    TilPostRepository tilPostRepository;

    @Autowired
    MemberRepository memberRepository;

    @Autowired
    CategoryRepository categoryRepository;

    @Autowired
    EntityManager em;

    Member me;
    Member other;
    Category spring;
    Category db;
    TilPost jpaPost;

    @BeforeEach
    void setUp() {
        me = memberRepository.save(member("me@test.com", "열공러"));
        other = memberRepository.save(member("other@test.com", "다른사람"));
        spring = categoryRepository.save(new Category("Spring", 2));
        db = categoryRepository.save(new Category("DB", 3));

        jpaPost = savePost(me, db, "JPA 연관관계와 N+1", LocalDate.of(2026, 12, 3));
        savePost(me, spring, "Security 필터 체인", LocalDate.of(2026, 12, 15));
        savePost(me, db, "인덱스 정리", LocalDate.of(2026, 12, 10));
        savePost(other, db, "남이 쓴 JPA 글", LocalDate.of(2026, 12, 14));

        flushAndClear();
    }

    // =====================================================================
    @Nested
    @DisplayName("내 TIL 목록 findMyTils() - 조건 없음")
    class FindMyTils {

        @Test
        @DisplayName("내 글만 학습 날짜 최신순으로 조회하고, 과목을 함께 가져온다")
        void findMyTils_all() {
            Page<TilPost> page = findMine(null, null, null, null, firstPage(10));

            assertThat(page.getTotalElements()).isEqualTo(3);
            assertThat(page.getContent()).extracting(TilPost::getTitle)
                    .containsExactly("Security 필터 체인", "인덱스 정리", "JPA 연관관계와 N+1");
            assertThat(page.getContent()).allSatisfy(t ->
                    assertThat(Hibernate.isInitialized(t.getCategory())).isTrue());   // 과목이 함께 로딩됨
        }

        @Test
        @DisplayName("2개씩 나누면 전체 3개, 2페이지이고 마지막 페이지에는 1개만 남는다")
        void findMyTils_paged() {
            Page<TilPost> first = findMine(null, null, null, null, firstPage(2));
            Page<TilPost> last = findMine(null, null, null, null, PageRequest.of(1, 2, LATEST));

            assertThat(first.getContent()).hasSize(2);
            assertThat(first.getTotalElements()).isEqualTo(3);   // 직접 지정한 countQuery 가 동작
            assertThat(first.getTotalPages()).isEqualTo(2);
            assertThat(last.getContent()).extracting(TilPost::getTitle).containsExactly("JPA 연관관계와 N+1");
            assertThat(last.isLast()).isTrue();
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("과목 필터 / 제목 검색")
    class Filter {

        @Test
        @DisplayName("과목 id 로 거른다")
        void findMyTils_category() {
            Page<TilPost> page = findMine(db.getId(), null, null, null, firstPage(10));

            assertThat(page.getContent()).extracting(TilPost::getTitle)
                    .containsExactly("인덱스 정리", "JPA 연관관계와 N+1");
        }

        @Test
        @DisplayName("제목 검색은 대소문자를 무시하고, 남의 글은 나오지 않는다")
        void findMyTils_title() {
            Page<TilPost> page = findMine(null, "jpa", null, null, firstPage(10));

            assertThat(page.getTotalElements()).isEqualTo(1);
            assertThat(page.getContent()).extracting(TilPost::getTitle).containsExactly("JPA 연관관계와 N+1");
        }

        @Test
        @DisplayName("과목 + 제목 검색")
        void findMyTils_categoryAndTitle() {
            Page<TilPost> dbJpa = findMine(db.getId(), "JPA", null, null, firstPage(10));
            Page<TilPost> springJpa = findMine(spring.getId(), "JPA", null, null, firstPage(10));

            assertThat(dbJpa.getContent()).extracting(TilPost::getTitle).containsExactly("JPA 연관관계와 N+1");
            assertThat(springJpa.getContent()).isEmpty();
            assertThat(springJpa.getTotalElements()).isZero();
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("학습 날짜 범위 from / to")
    class DateRange {

        @Test
        @DisplayName("from·to 는 그날도 포함한다")
        void findMyTils_inclusive() {
            Page<TilPost> page = findMine(null, null, LocalDate.of(2026, 12, 3), LocalDate.of(2026, 12, 10), firstPage(10));

            assertThat(page.getTotalElements()).isEqualTo(2);
            assertThat(page.getContent()).extracting(TilPost::getTitle)
                    .containsExactly("인덱스 정리", "JPA 연관관계와 N+1");
        }

        @Test
        @DisplayName("from 만 있으면 그날 이후 글, to 만 있으면 그날 이전 글")
        void findMyTils_openEnded() {
            Page<TilPost> fromOnly = findMine(null, null, LocalDate.of(2026, 12, 10), null, firstPage(10));
            Page<TilPost> toOnly = findMine(null, null, null, LocalDate.of(2026, 12, 9), firstPage(10));

            assertThat(fromOnly.getContent()).extracting(TilPost::getTitle)
                    .containsExactly("Security 필터 체인", "인덱스 정리");
            assertThat(toOnly.getContent()).extracting(TilPost::getTitle)
                    .containsExactly("JPA 연관관계와 N+1");
        }

        @Test
        @DisplayName("범위 안에 남의 글(12/14)이 있어도 내 글만 나온다")
        void findMyTils_onlyMine() {
            Page<TilPost> page = findMine(null, null, LocalDate.of(2026, 12, 14), LocalDate.of(2026, 12, 14), firstPage(10));

            assertThat(page.getContent()).isEmpty();
            assertThat(page.getTotalElements()).isZero();
        }

        @Test
        @DisplayName("과목·제목 검색과 함께 건다")
        void findMyTils_withCategoryAndTitle() {
            Page<TilPost> page = findMine(db.getId(), "정리", LocalDate.of(2026, 12, 1), LocalDate.of(2026, 12, 31), firstPage(10));

            assertThat(page.getContent()).extracting(TilPost::getTitle).containsExactly("인덱스 정리");
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("단건 조회 findByIdWithCategory()")
    class FindById {

        @Test
        @DisplayName("과목을 함께 가져오고, 작성일은 채워지며 색인·수정 시각은 비어 있다")
        void findByIdWithCategory() {
            TilPost found = tilPostRepository.findByIdWithCategory(jpaPost.getId()).orElseThrow();

            assertThat(Hibernate.isInitialized(found.getCategory())).isTrue();
            assertThat(found.getCategory().getName()).isEqualTo("DB");
            assertThat(found.getCreatedAt()).isNotNull();
            assertThat(found.getUpdatedAt()).isNull();
            assertThat(found.isIndexed()).isFalse();
        }

        @Test
        @DisplayName("없는 id 면 빈 Optional")
        void findByIdWithCategory_notFound() {
            assertThat(tilPostRepository.findByIdWithCategory(9999L)).isEmpty();
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("색인 상태 findAllNotIndexed() / markIndexed()")
    class IndexState {

        @Test
        @DisplayName("처음에는 모든 글이 미색인이고, 과목을 함께 가져온다")
        void findAllNotIndexed() {
            List<TilPost> result = tilPostRepository.findAllNotIndexed();

            assertThat(result).hasSize(4);   // 회원 구분 없이 전체 ( 기동 재색인 대상 )
            assertThat(result).allSatisfy(t ->
                    assertThat(Hibernate.isInitialized(t.getCategory())).isTrue());
        }

        @Test
        @DisplayName("markIndexed 한 글은 indexed_at 이 채워지고 재색인 대상에서 빠진다")
        void markIndexed() {
            LocalDateTime now = LocalDateTime.of(2026, 12, 16, 12, 0);

            int updated = tilPostRepository.markIndexed(jpaPost.getId(), now);

            assertThat(updated).isEqualTo(1);
            assertThat(tilPostRepository.findById(jpaPost.getId()).orElseThrow().getIndexedAt()).isEqualTo(now);
            assertThat(tilPostRepository.findAllNotIndexed())
                    .extracting(TilPost::getId)
                    .hasSize(3)
                    .doesNotContain(jpaPost.getId());
        }

        @Test
        @DisplayName("없는 글이면 0건 ( 색인 도중 삭제된 경우 )")
        void markIndexed_deleted() {
            assertThat(tilPostRepository.markIndexed(9999L, LocalDateTime.now())).isZero();
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("본문 컬럼 content")
    class Content {

        @Test
        @DisplayName("본문 컬럼은 MEDIUMTEXT 로 만든다 ( 타입을 비우면 MariaDB 에서 TINYTEXT 255바이트가 된다 )")
        void contentColumnIsMediumText() throws NoSuchFieldException {
            Column column = TilPost.class.getDeclaredField("content").getAnnotation(Column.class);

            assertThat(column.columnDefinition()).isEqualTo("MEDIUMTEXT");
            assertThat(column.nullable()).isFalse();
        }

        @Test
        @DisplayName("한글 20,000자 본문을 저장하고 그대로 다시 읽는다")
        void saveMaxKoreanContent() {
            String content = "가".repeat(20_000);
            TilPost saved = tilPostRepository.save(TilPost.builder()
                    .member(me).category(db).title("긴 글").content(content)
                    .studyDate(LocalDate.of(2026, 12, 18)).build());
            flushAndClear();

            assertThat(tilPostRepository.findById(saved.getId()).orElseThrow().getContent()).isEqualTo(content);
        }
    }

    // ===== 테스트 데이터 =====

    private TilPost savePost(Member member, Category category, String title, LocalDate studyDate) {
        return tilPostRepository.save(TilPost.builder()
                .member(member)
                .category(category)
                .title(title)
                .content("본문")
                .studyDate(studyDate)
                .build());
    }

    private Page<TilPost> findMine(Long categoryId, String title, LocalDate from, LocalDate to, Pageable pageable) {
        return tilPostRepository.findMyTils(me.getId(), categoryId, title, from, to, pageable);
    }

    private static Pageable firstPage(int size) {
        return PageRequest.of(0, size, LATEST);
    }

    /** INSERT 를 DB 에 반영(flush)하고 1차 캐시를 비운다(clear). 이후 조회가 실제 SQL 로 DB 를 읽는다. */
    private void flushAndClear() {
        em.flush();
        em.clear();
    }

    /** BE1 Member 는 아이디·비밀번호(BCrypt 해시)가 필수다. 아이디는 이메일 @ 앞부분, 비밀번호는 아무 값이나 넣는다. */
    private static Member member(String email, String nickname) {
        return Member.builder()
                .username(email.substring(0, email.indexOf('@')))
                .email(email).password("{test}password").nickname(nickname).build();
    }

}
