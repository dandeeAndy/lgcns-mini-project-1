package com.lgcns.miniproject1.chat;

import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface ChatMessageRepository extends JpaRepository<ChatMessage, Long> {

    // GET /api/chat/messages: 로그인한 회원의 대화만, 오래된 것부터(화면 아래쪽이 최신)
    // member.id 처럼 연관 엔티티의 필드로도 쿼리 메서드를 만들 수 있다
    List<ChatMessage> findByMemberIdOrderByCreatedAtAscIdAsc(Long memberId);
}
