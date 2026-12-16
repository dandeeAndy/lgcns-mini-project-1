package com.lgcns.miniproject1.chat.dto;

import com.lgcns.miniproject1.chat.ChatRoom;

import java.time.LocalDateTime;

/** 채팅 목록 한 줄 */
public record ChatRoomResponse(Long id, String title, LocalDateTime lastMessageAt) {

    public static ChatRoomResponse from(ChatRoom room) {
        return new ChatRoomResponse(room.getId(), room.getTitle(), room.getLastMessageAt());
    }
}
