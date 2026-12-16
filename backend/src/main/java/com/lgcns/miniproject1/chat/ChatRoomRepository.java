package com.lgcns.miniproject1.chat;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface ChatRoomRepository extends JpaRepository<ChatRoom, Long> {

    Page<ChatRoom> findByMemberId(Long memberId, Pageable pageable);   // 내 채팅 목록

    Optional<ChatRoom> findByIdAndMemberId(Long id, Long memberId);    // 내 대화방인지 확인 (남의 것이면 없음)
}
