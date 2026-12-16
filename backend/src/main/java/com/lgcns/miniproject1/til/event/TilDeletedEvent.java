package com.lgcns.miniproject1.til.event;

/**
 * TIL 이 삭제되었다는 이벤트. 커밋 뒤 TilIndexer 가 받아 AI 서비스에 색인 삭제를 요청한다.
 */
public record TilDeletedEvent(Long postId) {
}
