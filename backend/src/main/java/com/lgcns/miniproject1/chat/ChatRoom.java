package com.lgcns.miniproject1.chat;

import com.lgcns.miniproject1.member.Member;
import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;
import org.hibernate.annotations.CreationTimestamp;

import java.time.LocalDateTime;

/**
 * 대화방 테이블(chat_room). 챗봇 화면 옆의 "기존 채팅 목록" 한 줄 = 한 행.
 * 회원 1 : 대화방 N, 대화방 1 : 메시지 N. 새 채팅에서 첫 질문이 성공하면 만들어진다.
 */
@Entity
@Table(name = "chat_room",
        indexes = @Index(name = "idx_chat_room_member_last", columnList = "member_id, last_message_at"))
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class ChatRoom {

    static final int TITLE_MAX = 30;

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "chat_room_id")
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "member_id", nullable = false)
    private Member member;

    @Column(name = "title", nullable = false, length = 50)
    private String title; // 첫 질문 앞 30자 (목록에 보이는 이름)

    @Column(name = "last_message_at", nullable = false)
    private LocalDateTime lastMessageAt; // 목록을 최근 대화 순으로 정렬

    @CreationTimestamp
    @Column(name = "created_at", nullable = false, updatable = false)
    private LocalDateTime createdAt;

    public ChatRoom(Member member, String firstQuestion) {
        this.member = member;
        this.title = titleOf(firstQuestion);
        this.lastMessageAt = LocalDateTime.now();
    }

    /** 새 메시지가 오면 목록 맨 위로 */
    public void touch() {
        this.lastMessageAt = LocalDateTime.now();
    }

    /** 줄바꿈은 띄어쓰기로 바꾸고 30자까지만 */
    static String titleOf(String question) {
        String oneLine = question.replaceAll("\\s+", " ").strip();
        return oneLine.length() > TITLE_MAX ? oneLine.substring(0, TITLE_MAX) + "…" : oneLine;
    }
}
