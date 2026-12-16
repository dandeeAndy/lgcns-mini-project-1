package com.lgcns.miniproject1.chat;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ChatMessageRepository extends JpaRepository<ChatMessage, Long> {

    // GET /api/chat/messages?roomId=: 대화방 하나의 메시지를 페이지로. 정렬은 Pageable로 넘긴다(최신부터).
    // room.id 처럼 연관 엔티티의 필드로도 쿼리 메서드를 만들 수 있다
    Page<ChatMessage> findByRoomId(Long roomId, Pageable pageable);
}
