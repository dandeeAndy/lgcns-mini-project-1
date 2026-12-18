package com.lgcns.miniproject1.til.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.willThrow;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import java.time.LocalDate;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.web.client.ResourceAccessException;

import com.lgcns.miniproject1.aiclient.AiClient;
import com.lgcns.miniproject1.aiclient.AiIndexRequest;
import com.lgcns.miniproject1.category.Category;
import com.lgcns.miniproject1.category.CategoryRepository;
import com.lgcns.miniproject1.member.Member;
import com.lgcns.miniproject1.member.MemberRepository;
import com.lgcns.miniproject1.til.dto.TilDTO;
import com.lgcns.miniproject1.til.entity.TilPost;
import com.lgcns.miniproject1.til.repository.TilPostRepository;

/**
 * 저장 → 커밋 → 색인 → indexed_at 기록 흐름 통합 테스트
 *  - @Transactional 을 붙이지 않는다. 실제로 커밋되어야 AFTER_COMMIT 리스너(TilIndexer)가 실행되기 때문이다.
 *    그래서 테스트가 끝나면 @AfterEach 에서 데이터를 직접 지운다.
 *  - AI 서비스는 부르지 않는다. AiClient 는 @MockitoBean 가짜 객체다 (CLAUDE.md 6.2).
 */
@SpringBootTest
@ActiveProfiles("test")
class TilIndexIntegrationTest {

    @MockitoBean
    AiClient aiClient;

    @Autowired
    TilService tilService;

    @Autowired
    TilPostRepository tilPostRepository;

    @Autowired
    MemberRepository memberRepository;

    @Autowired
    CategoryRepository categoryRepository;

    Member me;
    Category db;

    @BeforeEach
    void setUp() {
        me = memberRepository.save(member("index-me@test.com", "열공러"));
        db = defaultCategory("DB");
    }

    @AfterEach
    void tearDown() {
        //기본 과목은 다른 테스트도 쓰므로 지우지 않는다. 이 테스트가 만든 글과 회원만 지운다
        tilPostRepository.deleteAll();
        memberRepository.deleteAll();
    }

    @Test
    @DisplayName("작성이 커밋되면 색인을 요청하고, 성공하면 indexed_at 이 채워진다")
    void create_indexesAfterCommit() {
        TilDTO.Response created = tilService.createTil(me.getId(), request("JPA 연관관계와 N+1"));

        //응답은 커밋 전에 만들어지므로 indexed=false 로 나간다 ( 목록을 다시 조회하면 "색인됨" )
        assertThat(created.isIndexed()).isFalse();

        ArgumentCaptor<AiIndexRequest> captor = ArgumentCaptor.forClass(AiIndexRequest.class);
        verify(aiClient).index(captor.capture());
        assertThat(captor.getValue()).isEqualTo(new AiIndexRequest(
                created.getId(), me.getId(), "JPA 연관관계와 N+1", "DB", "2026-12-03", "## 문제"));

        assertThat(reload(created.getId()).getIndexedAt()).isNotNull();
    }

    @Test
    @DisplayName("AI 서비스가 실패해도 글은 저장되고, indexed_at 은 비어 있다 ( 기동 때 재색인 대상 )")
    void create_aiFailure_keepsPost() {
        willThrow(new ResourceAccessException("Connection refused")).given(aiClient).index(any());

        TilDTO.Response created = tilService.createTil(me.getId(), request("JPA 연관관계와 N+1"));

        TilPost saved = reload(created.getId());
        assertThat(saved.getTitle()).isEqualTo("JPA 연관관계와 N+1");
        assertThat(saved.getIndexedAt()).isNull();
        assertThat(tilService.findNotIndexed()).extracting("postId").containsExactly(created.getId());
    }

    @Test
    @DisplayName("수정하면 indexed_at 을 비우고 다시 색인한다 ( 재색인이 실패하면 빈 채로 남는다 )")
    void update_clearsAndReindexes() {
        TilDTO.Response created = tilService.createTil(me.getId(), request("JPA 연관관계와 N+1"));
        assertThat(reload(created.getId()).getIndexedAt()).isNotNull();

        willThrow(new ResourceAccessException("timeout")).given(aiClient).index(any());
        tilService.updateTil(me.getId(), created.getId(), request("JPA N+1 해결"));

        assertThat(reload(created.getId()).getIndexedAt()).isNull();
    }

    @Test
    @DisplayName("삭제가 커밋되면 색인 삭제를 요청한다")
    void delete_removesIndexAfterCommit() {
        TilDTO.Response created = tilService.createTil(me.getId(), request("JPA 연관관계와 N+1"));

        tilService.deleteTil(me.getId(), created.getId());

        verify(aiClient).deleteIndex(created.getId());
        assertThat(tilPostRepository.existsById(created.getId())).isFalse();
    }

    @Test
    @DisplayName("남의 글 삭제처럼 실패한 요청은 AI 서비스를 부르지 않는다")
    void forbidden_doesNotCallAi() {
        Member other = memberRepository.save(member("index-other@test.com", "다른사람"));
        TilDTO.Response created = tilService.createTil(me.getId(), request("JPA 연관관계와 N+1"));

        try {
            tilService.deleteTil(other.getId(), created.getId());
        } catch (RuntimeException expected) {
            // 403
        }

        verify(aiClient, never()).deleteIndex(any());
    }

    // ===== 테스트 데이터 =====

    private TilDTO.Request request(String title) {
        return TilDTO.Request.builder()
                .title(title)
                .content("## 문제")
                .categoryId(db.getId())
                .studyDate(LocalDate.of(2026, 12, 3))
                .build();
    }

    private TilPost reload(Long id) {
        return tilPostRepository.findById(id).orElseThrow();
    }

    /** BE1 Member 는 비밀번호(BCrypt 해시)가 필수다. 테스트에서는 아무 값이나 넣는다. */
    private static Member member(String email, String nickname) {
        // 아이디는 이메일 @ 앞부분 (아이디 규칙에 맞게 - 는 _ 로)
        return Member.builder()
                .username(email.substring(0, email.indexOf('@')).replace('-', '_'))
                .email(email).password("{test}password").nickname(nickname).build();
    }

    /** 기본 과목(Java, Spring, DB, Frontend, AI)은 기동할 때 BE1 의 CategoryInitializer 가 넣어 둔다. */
    private Category defaultCategory(String name) {
        return categoryRepository.findAllByOrderBySortOrderAsc().stream()
                .filter(c -> c.getName().equals(name))
                .findFirst()
                .orElseThrow();
    }

}
