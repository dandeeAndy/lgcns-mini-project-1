package com.lgcns.miniproject1.chat;

import com.lgcns.miniproject1.member.Member;
import com.lgcns.miniproject1.member.MemberRepository;
import jakarta.persistence.EntityManager;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.test.context.ActiveProfiles;

import java.time.LocalDateTime;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * 대화방·대화 Repository (Query Method) 테스트.
 *  - @DataJpaTest : JPA 빈만 띄우고 H2 를 쓴다. 테스트가 끝나면 롤백된다.
 *  - 남의 대화방은 조회되지 않는지(findByIdAndMemberId), 정렬·페이징이 화면 순서대로인지 본다.
 */
@DataJpaTest
@ActiveProfiles("test")
class ChatRepositoryTest {

    @Autowired ChatRoomRepository chatRoomRepository;
    @Autowired ChatMessageRepository chatMessageRepository;
    @Autowired MemberRepository memberRepository;
    @Autowired EntityManager em;

    Member me;
    Member other;

    @BeforeEach
    void setUp() {
        me = memberRepository.save(Member.builder().username("lemon01").email("lemon@test.com")
                .password("$2a$10$hash").nickname("레몬").build());
        other = memberRepository.save(Member.builder().username("other01").email("other@test.com")
                .password("$2a$10$hash").nickname("다른사람").build());
    }

    private ChatRoom room(Member member, String title) {
        return chatRoomRepository.save(new ChatRoom(member, title));
    }

    private ChatMessage message(ChatRoom room, ChatRole role, String content) {
        return chatMessageRepository.save(ChatMessage.builder()
                .member(room.getMember()).room(room).role(role).content(content).build());
    }

    @Test
    @DisplayName("findByIdAndMemberId: 내 대화방만 찾고, 남의 방 번호로는 빈 값")
    void findMyRoomOnly() {
        ChatRoom mine = room(me, "내 질문");
        ChatRoom others = room(other, "남의 질문");

        assertThat(chatRoomRepository.findByIdAndMemberId(mine.getId(), me.getId())).isPresent();
        assertThat(chatRoomRepository.findByIdAndMemberId(others.getId(), me.getId())).isEmpty();
        assertThat(chatRoomRepository.findByIdAndMemberId(-1L, me.getId())).isEmpty();
    }

    @Test
    @DisplayName("findByMemberId: 내 방만, 정렬(최근 대화순)·페이징 정보가 맞다")
    void myRoomsPaged() {
        ChatRoom first = room(me, "첫 질문");
        ChatRoom second = room(me, "둘째 질문");
        ChatRoom third = room(me, "셋째 질문");
        room(other, "남의 질문");
        // 첫 방에서 가장 최근에 다시 대화했다고 둔다(시계 해상도에 기대지 않게 시각을 직접 넣는다)
        em.createQuery("update ChatRoom r set r.lastMessageAt = :at where r.id = :id")
                .setParameter("at", LocalDateTime.now().plusMinutes(5))
                .setParameter("id", first.getId())
                .executeUpdate();
        em.clear();

        Sort recent = Sort.by(Sort.Order.desc("lastMessageAt"), Sort.Order.desc("id"));
        Page<ChatRoom> page0 = chatRoomRepository.findByMemberId(me.getId(), PageRequest.of(0, 2, recent));
        Page<ChatRoom> page1 = chatRoomRepository.findByMemberId(me.getId(), PageRequest.of(1, 2, recent));

        assertThat(page0.getTotalElements()).isEqualTo(3);
        assertThat(page0.getTotalPages()).isEqualTo(2);
        assertThat(page0.getContent()).extracting(ChatRoom::getId).containsExactly(first.getId(), third.getId());
        assertThat(page1.getContent()).extracting(ChatRoom::getId).containsExactly(second.getId());
    }

    @Test
    @DisplayName("대화 조회: 그 방의 대화만, 최근 것부터. 앞 대화용 메서드는 개수 상한(Pageable)을 지킨다")
    void messagesOfRoomNewestFirst() {
        ChatRoom mine = room(me, "질문 1");
        ChatRoom another = room(me, "다른 방");
        ChatMessage q1 = message(mine, ChatRole.USER, "질문 1");
        ChatMessage a1 = message(mine, ChatRole.ASSISTANT, "답 1");
        ChatMessage q2 = message(mine, ChatRole.USER, "질문 2");
        ChatMessage a2 = message(mine, ChatRole.ASSISTANT, "답 2");
        message(another, ChatRole.USER, "섞이면 안 되는 질문");

        Page<ChatMessage> page = chatMessageRepository.findByRoomId(mine.getId(),
                PageRequest.of(0, 10, Sort.by(Sort.Order.desc("createdAt"), Sort.Order.desc("id"))));
        assertThat(page.getContent()).extracting(ChatMessage::getId)
                .containsExactly(a2.getId(), q2.getId(), a1.getId(), q1.getId());

        List<ChatMessage> recentTwo = chatMessageRepository.findByRoomIdOrderByCreatedAtDescIdDesc(
                mine.getId(), PageRequest.of(0, 2));
        assertThat(recentTwo).extracting(ChatMessage::getContent).containsExactly("답 2", "질문 2");
    }
}
