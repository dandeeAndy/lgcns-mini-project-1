package com.lgcns.miniproject1.til.event;

import java.time.LocalDate;

import com.lgcns.miniproject1.til.entity.TilPost;

/**
 * TIL 이 작성·수정되었다는 이벤트. 커밋 뒤 TilIndexer 가 받아 AI 서비스에 색인을 요청한다.
 * 커밋 뒤에는 엔티티를 다시 읽지 않도록 색인에 필요한 값을 모두 담는다.
 */
public record TilSavedEvent(
        Long postId,
        Long memberId,
        String title,
        String category,
        LocalDate studyDate,
        String content) {

    /** 과목(category)이 로딩된 TilPost 로 만든다. member 는 프록시여도 getId() 는 추가 SELECT 가 없다. */
    public static TilSavedEvent from(TilPost post) {
        return new TilSavedEvent(
                post.getId(),
                post.getMember().getId(),
                post.getTitle(),
                post.getCategory().getName(),
                post.getStudyDate(),
                post.getContent());
    }
}
