package com.lgcns.miniproject1.til.service;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Set;

import org.springframework.context.ApplicationEventPublisher;
import org.springframework.data.domain.Page;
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

    //정렬을 허용하는 필드. @Query 에 붙는 정렬은 미리 검사되지 않아, 없는 필드면 실행 중 500 이 나므로 막는다
    private static final Set<String> SORTABLE_FIELDS = Set.of("studyDate", "id", "title", "createdAt");

    // 페이징 처리된 내 TIL 목록 ( 과목 필터, 제목 검색은 값이 있을 때만 건다 )
    public Page<TilDTO.SimpleResponse> getMyTils(Long memberId, Long categoryId, String q, Pageable pageable) {
        validateSort(pageable.getSort());
        String keyword = (q == null || q.isBlank()) ? null : q.strip();

        Page<TilPost> posts;
        if (categoryId == null && keyword == null) {
            posts = tilPostRepository.findByMemberId(memberId, pageable);
        } else if (keyword == null) {
            posts = tilPostRepository.findByMemberIdAndCategoryId(memberId, categoryId, pageable);
        } else if (categoryId == null) {
            posts = tilPostRepository.findByMemberIdAndTitleContainingIgnoreCase(memberId, keyword, pageable);
        } else {
            posts = tilPostRepository.findByMemberIdAndCategoryIdAndTitleContainingIgnoreCase(
                    memberId, categoryId, keyword, pageable);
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

    private void validateSort(Sort sort) {
        for (Sort.Order order : sort) {
            if (!SORTABLE_FIELDS.contains(order.getProperty())) {
                throw new BusinessException(ErrorCode.TIL_INVALID_SORT, order.getProperty());
            }
        }
    }

    private Category getCategory(Long categoryId) {
        return categoryRepository.findById(categoryId)
                .orElseThrow(() -> new BusinessException(ErrorCode.CATEGORY_NOT_FOUND));
    }
}
