package com.lgcns.miniproject1.til.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.context.event.ApplicationEvents;
import org.springframework.test.context.event.RecordApplicationEvents;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.transaction.annotation.Transactional;

import com.lgcns.miniproject1.aiclient.AiClient;
import com.lgcns.miniproject1.category.Category;
import com.lgcns.miniproject1.category.CategoryRepository;
import com.lgcns.miniproject1.exception.BusinessException;
import com.lgcns.miniproject1.exception.ErrorCode;
import com.lgcns.miniproject1.member.Member;
import com.lgcns.miniproject1.member.MemberRepository;
import com.lgcns.miniproject1.til.dto.TilDTO;
import com.lgcns.miniproject1.til.entity.TilPost;
import com.lgcns.miniproject1.til.event.TilDeletedEvent;
import com.lgcns.miniproject1.til.event.TilSavedEvent;
import com.lgcns.miniproject1.til.repository.TilPostRepository;

import jakarta.persistence.EntityManager;

/**
 * TilService 통합 테스트
 * - test 프로파일(application-test.properties)의 H2 인메모리 DB 를 사용한다.
 * - @Transactional 로 각 테스트가 끝나면 롤백되므로 테스트끼리 데이터가 섞이지 않는다.
 *
 *   회원  | TIL ( 과목, 학습 날짜 )
 *   ----- | ------------------------------------------------------
 *   me    | JPA 연관관계와 N+1 (DB, 12/03), Security 필터 체인 (Spring, 12/15), 인덱스 정리 (DB, 12/10)
 *   other | 남이 쓴 JPA 글 (DB, 12/14)
 */
@SpringBootTest
@ActiveProfiles("test")
@Transactional
@RecordApplicationEvents
class TilServiceTest {

    private static final Pageable FIRST_PAGE =
            PageRequest.of(0, 10, Sort.by(Sort.Direction.DESC, "studyDate", "id"));

    //테스트에서는 AI 서비스를 부르지 않는다 (CLAUDE.md 6.2)
    //이 클래스는 롤백되므로 AFTER_COMMIT 색인 리스너가 실행되지 않는다. 발행된 이벤트만 확인한다
    @MockitoBean
    AiClient aiClient;

    @Autowired
    ApplicationEvents events;

    @Autowired
    TilService tilService;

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
    Category db;
    Category spring;
    TilPost jpaPost;     // me 의 글
    TilPost otherPost;   // other 의 글

    @BeforeEach
    void setUp() {
        me = memberRepository.save(member("me@test.com", "열공러"));
        other = memberRepository.save(member("other@test.com", "다른사람"));
        db = defaultCategory("DB");
        spring = defaultCategory("Spring");

        jpaPost = savePost(me, db, "JPA 연관관계와 N+1", LocalDate.of(2026, 12, 3));
        savePost(me, spring, "Security 필터 체인", LocalDate.of(2026, 12, 15));
        savePost(me, db, "인덱스 정리", LocalDate.of(2026, 12, 10));
        otherPost = savePost(other, db, "남이 쓴 JPA 글", LocalDate.of(2026, 12, 14));

        flushAndClear();
    }

    // =====================================================================
    @Nested
    @DisplayName("상세 조회 getTil()")
    class GetTil {

        @Test
        @DisplayName("본인 글은 과목 이름과 함께 조회한다")
        void getTil_owner() {
            TilDTO.Response result = tilService.getTil(me.getId(), jpaPost.getId());

            assertThat(result.getTitle()).isEqualTo("JPA 연관관계와 N+1");
            assertThat(result.getCategoryName()).isEqualTo("DB");
            assertThat(result.isIndexed()).isFalse();
            assertThat(result.getUpdatedAt()).isNull();
        }

        @Test
        @DisplayName("남의 글이면 403 - 볼 수 없는 글입니다.")
        void getTil_otherMember() {
            assertThatThrownBy(() -> tilService.getTil(me.getId(), otherPost.getId()))
                    .isInstanceOf(BusinessException.class)
                    .hasMessage("볼 수 없는 글입니다.")
                    .extracting("errorCode").isEqualTo(ErrorCode.TIL_FORBIDDEN);
        }

        @Test
        @DisplayName("없는 글이면 404 - 글을 찾을 수 없습니다.")
        void getTil_notFound() {
            assertThatThrownBy(() -> tilService.getTil(me.getId(), 9999L))
                    .isInstanceOf(BusinessException.class)
                    .hasMessage("글을 찾을 수 없습니다.")
                    .extracting("errorCode").isEqualTo(ErrorCode.TIL_NOT_FOUND);
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("작성 createTil()")
    class CreateTil {

        @Test
        @DisplayName("로그인 사용자를 작성자로 저장하고, 제목 앞뒤 공백을 지운다")
        void createTil() {
            TilDTO.Response result = tilService.createTil(me.getId(),
                    request("  새 글  ", spring.getId(), LocalDate.of(2026, 12, 16)));
            flushAndClear();

            TilPost saved = tilPostRepository.findByIdWithCategory(result.getId()).orElseThrow();
            assertThat(saved.getTitle()).isEqualTo("새 글");
            assertThat(saved.getMember().getId()).isEqualTo(me.getId());
            assertThat(saved.getCategory().getName()).isEqualTo("Spring");
            assertThat(saved.getCreatedAt()).isNotNull();
            assertThat(saved.isIndexed()).isFalse();
        }

        @Test
        @DisplayName("없는 과목이면 404 - 과목을 찾을 수 없습니다.")
        void createTil_categoryNotFound() {
            assertThatThrownBy(() -> tilService.createTil(me.getId(),
                    request("새 글", 9999L, LocalDate.of(2026, 12, 16))))
                    .isInstanceOf(BusinessException.class)
                    .hasMessage("과목을 찾을 수 없습니다.")
                    .extracting("errorCode").isEqualTo(ErrorCode.CATEGORY_NOT_FOUND);
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("수정 updateTil()")
    class UpdateTil {

        @Test
        @DisplayName("본인 글을 고치면 내용이 바뀌고 수정 시각이 남으며 색인은 비워진다")
        void updateTil_owner() {
            TilPost post = tilPostRepository.findById(jpaPost.getId()).orElseThrow();
            ReflectionTestUtils.setField(post, "indexedAt", LocalDateTime.of(2026, 12, 3, 10, 0));
            flushAndClear();

            tilService.updateTil(me.getId(), jpaPost.getId(),
                    request("JPA N+1 해결", spring.getId(), LocalDate.of(2026, 12, 4)));
            flushAndClear();

            TilPost updated = tilPostRepository.findByIdWithCategory(jpaPost.getId()).orElseThrow();
            assertThat(updated.getTitle()).isEqualTo("JPA N+1 해결");
            assertThat(updated.getCategory().getName()).isEqualTo("Spring");
            assertThat(updated.getStudyDate()).isEqualTo(LocalDate.of(2026, 12, 4));
            assertThat(updated.getUpdatedAt()).isNotNull();
            assertThat(updated.getIndexedAt()).isNull();
        }

        @Test
        @DisplayName("남의 글을 고치면 403 이고 내용은 그대로다")
        void updateTil_otherMember() {
            assertThatThrownBy(() -> tilService.updateTil(me.getId(), otherPost.getId(),
                    request("남이 고침", db.getId(), LocalDate.of(2026, 12, 4))))
                    .isInstanceOf(BusinessException.class)
                    .extracting("errorCode").isEqualTo(ErrorCode.TIL_FORBIDDEN);
            flushAndClear();

            assertThat(tilPostRepository.findById(otherPost.getId()).orElseThrow().getTitle())
                    .isEqualTo("남이 쓴 JPA 글");
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("삭제 deleteTil()")
    class DeleteTil {

        @Test
        @DisplayName("본인 글을 지운다")
        void deleteTil_owner() {
            tilService.deleteTil(me.getId(), jpaPost.getId());
            flushAndClear();

            assertThat(tilPostRepository.existsById(jpaPost.getId())).isFalse();
        }

        @Test
        @DisplayName("남의 글을 지우면 403 이고 글은 남아 있다")
        void deleteTil_otherMember() {
            assertThatThrownBy(() -> tilService.deleteTil(me.getId(), otherPost.getId()))
                    .isInstanceOf(BusinessException.class)
                    .extracting("errorCode").isEqualTo(ErrorCode.TIL_FORBIDDEN);
            flushAndClear();

            assertThat(tilPostRepository.existsById(otherPost.getId())).isTrue();
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("목록 getMyTils()")
    class GetMyTils {

        @Test
        @DisplayName("조건이 없으면 내 글만 학습 날짜 최신순으로 조회한다")
        void getMyTils_all() {
            Page<TilDTO.SimpleResponse> page = tilService.getMyTils(me.getId(), null, null, null, null, FIRST_PAGE);

            assertThat(page.getTotalElements()).isEqualTo(3);
            assertThat(page.getContent()).extracting(TilDTO.SimpleResponse::getTitle)
                    .containsExactly("Security 필터 체인", "인덱스 정리", "JPA 연관관계와 N+1");
        }

        @Test
        @DisplayName("공백만 있는 검색어는 검색하지 않은 것으로 본다")
        void getMyTils_blankKeyword() {
            Page<TilDTO.SimpleResponse> page = tilService.getMyTils(me.getId(), null, "   ", null, null, FIRST_PAGE);

            assertThat(page.getTotalElements()).isEqualTo(3);
        }

        @Test
        @DisplayName("과목으로 거른다")
        void getMyTils_category() {
            Page<TilDTO.SimpleResponse> page = tilService.getMyTils(me.getId(), db.getId(), null, null, null, FIRST_PAGE);

            assertThat(page.getContent()).extracting(TilDTO.SimpleResponse::getTitle)
                    .containsExactly("인덱스 정리", "JPA 연관관계와 N+1");
        }

        @Test
        @DisplayName("제목 검색은 대소문자를 무시하고, 남의 글은 나오지 않는다")
        void getMyTils_keyword() {
            Page<TilDTO.SimpleResponse> page = tilService.getMyTils(me.getId(), null, " jpa ", null, null, FIRST_PAGE);

            assertThat(page.getContent()).extracting(TilDTO.SimpleResponse::getTitle)
                    .containsExactly("JPA 연관관계와 N+1");
        }

        @Test
        @DisplayName("요청의 정렬·크기 값은 무시하고 학습 날짜 최신순 10개로 조회한다")
        void getMyTils_ignoresSortAndSize() {
            Pageable requested = PageRequest.of(0, 2000, Sort.by("member.password"));

            Page<TilDTO.SimpleResponse> page = tilService.getMyTils(me.getId(), null, null, null, null, requested);

            assertThat(page.getSize()).isEqualTo(10);
            assertThat(page.getContent()).extracting(TilDTO.SimpleResponse::getTitle)
                    .containsExactly("Security 필터 체인", "인덱스 정리", "JPA 연관관계와 N+1");
        }

        @Test
        @DisplayName("페이지 번호는 그대로 쓴다 ( 범위를 넘으면 빈 목록 )")
        void getMyTils_pageOutOfRange() {
            Page<TilDTO.SimpleResponse> page = tilService.getMyTils(me.getId(), null, null, null, null, PageRequest.of(5, 10));

            assertThat(page.getContent()).isEmpty();
            assertThat(page.getTotalElements()).isEqualTo(3);
        }

        @Test
        @DisplayName("검색어의 % · _ · ! 는 와일드카드가 아니라 글자 그대로 찾는다")
        void getMyTils_keywordWithLikeCharacters() {
            savePost(me, db, "snake_case 와 100% 정리", LocalDate.of(2026, 12, 1));
            flushAndClear();

            assertThat(titles(tilService.getMyTils(me.getId(), null, "_", null, null, FIRST_PAGE)))
                    .containsExactly("snake_case 와 100% 정리");
            assertThat(titles(tilService.getMyTils(me.getId(), null, "%", null, null, FIRST_PAGE)))
                    .containsExactly("snake_case 와 100% 정리");
            assertThat(titles(tilService.getMyTils(me.getId(), null, "!", null, null, FIRST_PAGE))).isEmpty();
        }

        @Test
        @DisplayName("과목 + 제목 검색을 함께 건다")
        void getMyTils_categoryAndKeyword() {
            Page<TilDTO.SimpleResponse> page = tilService.getMyTils(me.getId(), spring.getId(), "JPA", null, null, FIRST_PAGE);

            assertThat(page.getContent()).isEmpty();
        }

        @Test
        @DisplayName("학습 날짜 범위로 거르고, 시작·끝 날짜도 포함한다")
        void getMyTils_dateRange() {
            Page<TilDTO.SimpleResponse> page = tilService.getMyTils(me.getId(), null, null,
                    LocalDate.of(2026, 12, 10), LocalDate.of(2026, 12, 15), FIRST_PAGE);

            assertThat(page.getContent()).extracting(TilDTO.SimpleResponse::getTitle)
                    .containsExactly("Security 필터 체인", "인덱스 정리");
        }

        @Test
        @DisplayName("시작 날짜와 끝 날짜가 같으면 그날 쓴 글만 나온다")
        void getMyTils_sameDay() {
            Page<TilDTO.SimpleResponse> page = tilService.getMyTils(me.getId(), null, null,
                    LocalDate.of(2026, 12, 3), LocalDate.of(2026, 12, 3), FIRST_PAGE);

            assertThat(page.getContent()).extracting(TilDTO.SimpleResponse::getTitle)
                    .containsExactly("JPA 연관관계와 N+1");
        }

        @Test
        @DisplayName("시작 날짜가 끝 날짜보다 늦으면 끝 날짜(to) 칸의 400 이다")
        void getMyTils_fromAfterTo() {
            assertThatThrownBy(() -> tilService.getMyTils(me.getId(), null, null,
                    LocalDate.of(2026, 12, 15), LocalDate.of(2026, 12, 3), FIRST_PAGE))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(e -> {
                        assertThat(((BusinessException) e).getErrorCode()).isEqualTo(ErrorCode.INVALID_INPUT);
                        assertThat(((BusinessException) e).getField()).isEqualTo("to");
                    });
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("색인 이벤트 발행")
    class IndexEvents {

        @Test
        @DisplayName("작성하면 색인에 필요한 값을 담은 TilSavedEvent 가 1건 나온다")
        void createTil_publishesSavedEvent() {
            TilDTO.Response created = tilService.createTil(me.getId(),
                    request("새 글", spring.getId(), LocalDate.of(2026, 12, 16)));

            assertThat(events.stream(TilSavedEvent.class)).singleElement().satisfies(event -> {
                assertThat(event.postId()).isEqualTo(created.getId());
                assertThat(event.memberId()).isEqualTo(me.getId());
                assertThat(event.title()).isEqualTo("새 글");
                assertThat(event.category()).isEqualTo("Spring");
                assertThat(event.studyDate()).isEqualTo(LocalDate.of(2026, 12, 16));
                assertThat(event.content()).isEqualTo("본문");
            });
        }

        @Test
        @DisplayName("수정하면 바뀐 값으로 TilSavedEvent 가 나온다 ( 같은 postId 로 재색인 )")
        void updateTil_publishesSavedEvent() {
            tilService.updateTil(me.getId(), jpaPost.getId(),
                    request("JPA N+1 해결", spring.getId(), LocalDate.of(2026, 12, 4)));

            assertThat(events.stream(TilSavedEvent.class)).singleElement().satisfies(event -> {
                assertThat(event.postId()).isEqualTo(jpaPost.getId());
                assertThat(event.title()).isEqualTo("JPA N+1 해결");
                assertThat(event.category()).isEqualTo("Spring");
            });
        }

        @Test
        @DisplayName("삭제하면 TilDeletedEvent 가 나온다")
        void deleteTil_publishesDeletedEvent() {
            tilService.deleteTil(me.getId(), jpaPost.getId());

            assertThat(events.stream(TilDeletedEvent.class))
                    .containsExactly(new TilDeletedEvent(jpaPost.getId()));
        }

        @Test
        @DisplayName("남의 글(403)이나 없는 글(404)이면 이벤트가 나오지 않는다")
        void forbiddenOrNotFound_publishesNothing() {
            assertThatThrownBy(() -> tilService.updateTil(me.getId(), otherPost.getId(),
                    request("남이 고침", db.getId(), LocalDate.of(2026, 12, 4))))
                    .isInstanceOf(BusinessException.class);
            assertThatThrownBy(() -> tilService.deleteTil(me.getId(), 9999L))
                    .isInstanceOf(BusinessException.class);

            assertThat(events.stream(TilSavedEvent.class)).isEmpty();
            assertThat(events.stream(TilDeletedEvent.class)).isEmpty();
        }

        @Test
        @DisplayName("기동 재색인 대상은 indexed_at 이 빈 글이고, 과목 이름이 채워져 있다")
        void findNotIndexed() {
            TilPost post = tilPostRepository.findById(jpaPost.getId()).orElseThrow();
            ReflectionTestUtils.setField(post, "indexedAt", LocalDateTime.of(2026, 12, 3, 10, 0));
            flushAndClear();

            assertThat(tilService.findNotIndexed())
                    .hasSize(3)   // 전체 4건 중 색인된 1건 제외
                    .extracting(TilSavedEvent::category)
                    .doesNotContainNull();
        }
    }

    // ===== 테스트 데이터 =====

    private TilPost savePost(Member member, Category category, String title, LocalDate studyDate) {
        return tilPostRepository.save(TilPost.builder()
                .member(member)
                .category(category)
                .title(title)
                .content("## 정리\n" + title + " 본문")
                .studyDate(studyDate)
                .build());
    }

    private static TilDTO.Request request(String title, Long categoryId, LocalDate studyDate) {
        return TilDTO.Request.builder()
                .title(title)
                .content("본문")
                .categoryId(categoryId)
                .studyDate(studyDate)
                .build();
    }

    /** INSERT/UPDATE 를 DB 에 반영하고 1차 캐시를 비워, 이후 조회가 실제 SQL 로 DB 를 읽게 한다. */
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

    /** 기본 과목(Java, Spring, DB, Frontend, AI)은 기동할 때 BE1 의 CategoryInitializer 가 넣어 둔다. */
    private Category defaultCategory(String name) {
        return categoryRepository.findAllByOrderBySortOrderAsc().stream()
                .filter(c -> c.getName().equals(name))
                .findFirst()
                .orElseThrow();
    }


    private static List<String> titles(Page<TilDTO.SimpleResponse> page) {
        return page.getContent().stream().map(TilDTO.SimpleResponse::getTitle).toList();
    }

}
