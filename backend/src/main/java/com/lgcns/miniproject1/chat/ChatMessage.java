package com.lgcns.miniproject1.chat;

import com.lgcns.miniproject1.member.Member;
import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import org.hibernate.annotations.CreationTimestamp;

import java.time.LocalDateTime;

/**
 * 대화기록 테이블(chat_message). 학습 튜터와 주고받은 말풍선 하나 = 한 행.
 * 회원 1 : 메시지 N, 대화방(chat_room) 1 : 메시지 N. 채팅 목록에서 대화방을 고르면 GET /api/chat/messages?roomId= 로 보여 준다.
 * 저장은 Spring의 POST /api/chat이 AI 서비스 답을 받은 뒤 질문·답 두 줄을 한 트랜잭션으로 넣는다.
 * (AI의 ChatMemory = "LLM이 앞 대화를 기억하는 기능"과는 별개. 이건 화면에 다시 보여 줄 기록이다.)
 */
@Entity
@Table(name = "chat_message",
        indexes = @Index(name = "idx_chat_message_room_created", columnList = "chat_room_id, created_at"))
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class ChatMessage {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "chat_message_id")
    private Long id;

    // 연관관계의 주인: 외래키(member_id)를 이 테이블이 가진다. 단방향, 지연 로딩.
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "member_id", nullable = false)
    private Member member;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "chat_room_id", nullable = false)
    private ChatRoom room;

    @Enumerated(EnumType.STRING)
    @Column(name = "role", nullable = false, length = 20)
    private ChatRole role; // USER(질문) / ASSISTANT(튜터 답)

    @Column(name = "content", nullable = false, columnDefinition = "TEXT")
    private String content; // 질문은 최대 500자, 답변은 더 길 수 있어 TEXT

    // 튜터 답의 출처 칩 목록. 예: [{"postId":42,"title":"JPA 연관관계와 N+1","studyDate":"2026-12-03"}]
    // 글이 지워져도 기록은 남아야 해서 외래키 대신 JSON 글자로 저장한다. 화면은 postId로 "삭제된 글"인지 확인한다.
    @Column(name = "sources", columnDefinition = "TEXT")
    private String sources;

    // Tool 표시 이름 자리. AI 서비스가 Tool 이름을 보내지 않기로 해서(이슈 #24) 지금은 늘 null이다.
    @Column(name = "tool_name", length = 50)
    private String toolName;

    @CreationTimestamp
    @Column(name = "created_at", nullable = false, updatable = false)
    private LocalDateTime createdAt;

    @Builder
    public ChatMessage(Member member, ChatRoom room, ChatRole role, String content, String sources, String toolName) {
        this.member = member;
        this.room = room;
        this.role = role;
        this.content = content;
        this.sources = sources;
        this.toolName = toolName;
    }

    /** 소유자 검증용: 이 메시지가 로그인한 회원의 것인지 */
    public boolean isOwnedBy(Long memberId) {
        return this.member.getId().equals(memberId);
    }
}
