package com.lgcns.miniproject1.til.service;

import java.time.LocalDateTime;
import java.util.List;

import org.springframework.context.ApplicationEventPublisher;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import com.lgcns.miniproject1.category.Category;
import com.lgcns.miniproject1.category.CategoryRepository;
import com.lgcns.miniproject1.exception.BusinessException;
import com.lgcns.miniproject1.exception.ErrorCode;
import com.lgcns.miniproject1.member.MemberRepository;
import com.lgcns.miniproject1.til.dto.TilDTO;
import com.lgcns.miniproject1.til.entity.TilPost;
import com.lgcns.miniproject1.til.event.TilDeletedEvent;
import com.lgcns.miniproject1.til.event.TilSavedEvent;
import com.lgcns.miniproject1.til.repository.TilPostRepository;

import lombok.RequiredArgsConstructor;

/**
 * TIL 글 CRUD. 모든 메서드는 로그인 사용자 ID(memberId)를 받아 본인 글만 다룬다.
 */
@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class TilService {

    private final TilPostRepository tilPostRepository;
    private final MemberRepository memberRepository;
    private final CategoryRepository categoryRepository;
    private final ApplicationEventPublisher eventPublisher;

    //목록은 기획서대로 "학습 날짜 최신순, 한 페이지 10개"로 고정한다. 날짜가 같으면 나중에 쓴 글이 먼저다
    private static final int PAGE_SIZE = 10;
    private static final Sort LATEST = Sort.by(Sort.Direction.DESC, "studyDate", "id");

    // 페이징 처리된 내 TIL 목록 ( 과목 필터, 제목 검색은 값이 있을 때만 건다 )
    // 요청의 sort·size 값은 쓰지 않고 페이지 번호만 쓴다
    public Page<TilDTO.SimpleResponse> getMyTils(Long memberId, Long categoryId, String q, Pageable pageable) {
        Pageable page = PageRequest.of(pageable.getPageNumber(), PAGE_SIZE, LATEST);
        String keyword = (q == null || q.isBlank()) ? null : escapeLike(q.strip());

        Page<TilPost> posts;
        if (categoryId == null && keyword == null) {
            posts = tilPostRepository.findByMemberId(memberId, page);
        } else if (keyword == null) {
            posts = tilPostRepository.findByMemberIdAndCategoryId(memberId, categoryId, page);
        } else if (categoryId == null) {
            posts = tilPostRepository.findByMemberIdAndTitleContainingIgnoreCase(memberId, keyword, page);
        } else {
            posts = tilPostRepository.findByMemberIdAndCategoryIdAndTitleContainingIgnoreCase(
                    memberId, categoryId, keyword, page);
        }
        return posts.map(TilDTO.SimpleResponse::fromEntity);
    }

    public TilDTO.Response getTil(Long memberId, Long tilId) {
        return TilDTO.Response.fromEntity(getOwnedPost(memberId, tilId));
    }

    @Transactional
    public TilDTO.Response createTil(Long memberId, TilDTO.Request request) {
        Category category = getCategory(request.getCategoryId());

        TilPost post = TilPost.builder()
                //TilPost 와 Member 연관관계 저장 ( 프록시만 가져와 SELECT 를 줄인다 )
                .member(memberRepository.getReferenceById(memberId))
                //TilPost 와 Category 연관관계 저장
                .category(category)
                .title(request.getTitle().strip())
                .content(request.getContent())
                .studyDate(request.getStudyDate())
                .build();

        TilPost savedPost = tilPostRepository.save(post);
        //커밋 뒤 TilIndexer 가 AI 서비스에 색인을 요청한다
        eventPublisher.publishEvent(TilSavedEvent.from(savedPost));
        return TilDTO.Response.fromEntity(savedPost);
    }

    @Transactional
    public TilDTO.Response updateTil(Long memberId, Long tilId, TilDTO.Request request) {
        TilPost post = getOwnedPost(memberId, tilId);
        Category category = getCategory(request.getCategoryId());

        //변경 감지(Dirty Checking)로 트랜잭션이 끝날 때 UPDATE 된다. update() 가 indexed_at 을 비운다
        post.update(category, request.getTitle().strip(), request.getContent(), request.getStudyDate());
        //커밋 뒤 같은 postId 로 다시 색인한다 ( AI 서비스가 예전 조각을 지우고 새로 색인 )
        eventPublisher.publishEvent(TilSavedEvent.from(post));
        return TilDTO.Response.fromEntity(post);
    }

    @Transactional
    public void deleteTil(Long memberId, Long tilId) {
        TilPost post = getOwnedPost(memberId, tilId);
        tilPostRepository.delete(post);
        //커밋 뒤 TilIndexer 가 AI 서비스에 색인 삭제를 요청한다
        eventPublisher.publishEvent(new TilDeletedEvent(post.getId()));
    }

    //--------------------------------------------------------------------
    // 색인 상태 ( TilIndexer 가 사용 )
    //--------------------------------------------------------------------

    /**
     * 색인 API 가 성공하면 indexed_at 을 채운다.
     * AFTER_COMMIT 시점에는 원래 트랜잭션이 이미 끝났으므로 새 트랜잭션(REQUIRES_NEW)에서 UPDATE 한다.
     */
    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void markIndexed(Long postId) {
        tilPostRepository.markIndexed(postId, LocalDateTime.now());
    }

    /** 기동 재색인 대상 : indexed_at 이 빈 글 */
    public List<TilSavedEvent> findNotIndexed() {
        return tilPostRepository.findAllNotIndexed().stream()
                .map(TilSavedEvent::from)
                .toList();
    }

    // Helper methods

    /** 글이 없으면 404, 남의 글이면 403. */
    private TilPost getOwnedPost(Long memberId, Long tilId) {
        TilPost post = tilPostRepository.findByIdWithCategory(tilId)
                .orElseThrow(() -> new BusinessException(ErrorCode.TIL_NOT_FOUND));
        if (!post.isOwnedBy(memberId)) {
            throw new BusinessException(ErrorCode.TIL_FORBIDDEN);
        }
        return post;
    }

    /**
     * LIKE 에서 % 는 "아무 글자 여러 개", _ 는 "아무 글자 하나"라는 뜻이다.
     * 검색어에 들어 있는 % · _ 를 글자 그대로 찾도록 앞에 ! 를 붙인다 ( Repository 쿼리가 ESCAPE '!' 를 쓴다 ).
     */
    static String escapeLike(String keyword) {
        return keyword.replace("!", "!!").replace("%", "!%").replace("_", "!_");
    }

    private Category getCategory(Long categoryId) {
        return categoryRepository.findById(categoryId)
                .orElseThrow(() -> new BusinessException(ErrorCode.CATEGORY_NOT_FOUND));
    }
}
