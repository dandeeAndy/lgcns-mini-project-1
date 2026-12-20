package com.lgcns.miniproject1.chat;

import com.lgcns.miniproject1.aiclient.AiClient;
import com.lgcns.miniproject1.member.Member;
import com.lgcns.miniproject1.member.MemberRepository;
import jakarta.persistence.EntityManagerFactory;
import org.hibernate.SessionFactory;
import org.hibernate.stat.Statistics;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.bean.override.mockito.MockitoBean;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * N+1 확인: 채팅 목록·지난 대화·AI에 보낼 앞 대화를 조회할 때 SQL 수가
 * 대화방·대화가 1개일 때와 10개일 때 똑같은지 본다.
 * 응답 DTO가 member·room 같은 지연 로딩(LAZY) 연관을 건드리면 개수만큼 SELECT가 늘어나서 이 테스트가 깨진다.
 * (Hibernate Statistics 의 prepareStatementCount = 실제로 DB에 보낸 SQL 수)
 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:chatquerycount;MODE=MariaDB;DB_CLOSE_DELAY=-1",
        "spring.datasource.driver-class-name=org.h2.Driver",
        "spring.datasource.username=sa",
        "spring.datasource.password=",
        "spring.jpa.hibernate.ddl-auto=create-drop",
        "spring.jpa.properties.hibernate.generate_statistics=true",
        "jwt.secret=test-only-secret-key-for-junit-0123456789abcdef",
        "app.cors.allowed-origins=http://localhost:3000"
})
class ChatQueryCountTest {

    @Autowired ChatHistoryService chatHistoryService;
    @Autowired MemberRepository memberRepository;
    @Autowired ChatRoomRepository chatRoomRepository;
    @Autowired ChatMessageRepository chatMessageRepository;
    @Autowired EntityManagerFactory entityManagerFactory;

    @MockitoBean AiClient aiClient; // 테스트에서 AI 서비스를 부르지 않는다

    Statistics statistics;
    Member few;
    Member many;

    @BeforeEach
    void setUp() {
        chatMessageRepository.deleteAll();
        chatRoomRepository.deleteAll();
        memberRepository.deleteAll();
        few = memberRepository.save(Member.builder().username("few01").email("few@test.com")
                .password("$2a$10$hash").nickname("적은사람").build());
        many = memberRepository.save(Member.builder().username("many01").email("many@test.com")
                .password("$2a$10$hash").nickname("많은사람").build());
        statistics = entityManagerFactory.unwrap(SessionFactory.class).getStatistics();
    }

    /** 질문·답 한 쌍을 rooms 개의 방에 exchanges 번씩 저장하고 마지막 방 번호를 돌려준다 */
    private Long saveChats(Member member, int rooms, int exchanges) {
        Long roomId = null;
        for (int r = 0; r < rooms; r++) {
            roomId = null;
            for (int e = 0; e < exchanges; e++) {
                roomId = chatHistoryService.saveExchange(member.getId(), roomId, "질문 " + r + "-" + e,
                        "답 " + r + "-" + e, null, null);
            }
        }
        return roomId;
    }

    /** action 이 DB에 보낸 SQL 수 */
    private long sqlCount(Runnable action) {
        statistics.clear();
        action.run();
        return statistics.getPrepareStatementCount();
    }

    @Test
    @DisplayName("채팅 목록: 대화방이 1개든 10개든 SQL 수가 같다 (방마다 회원을 따로 SELECT 하지 않음)")
    void roomsQueryCountDoesNotGrow() {
        saveChats(few, 1, 1);
        saveChats(many, 10, 1);

        long one = sqlCount(() -> chatHistoryService.getRooms(few.getId(), 0, 20));
        long ten = sqlCount(() -> chatHistoryService.getRooms(many.getId(), 0, 20));

        assertThat(chatHistoryService.getRooms(many.getId(), 0, 20).getContent()).hasSize(10);
        assertThat(ten).isEqualTo(one);
    }

    @Test
    @DisplayName("지난 대화·앞 대화: 대화가 2줄이든 20줄이든 SQL 수가 같다 (줄마다 방·회원을 따로 SELECT 하지 않음)")
    void messagesQueryCountDoesNotGrow() {
        Long smallRoom = saveChats(few, 1, 1);
        Long bigRoom = saveChats(many, 1, 10);

        long messagesSmall = sqlCount(() -> chatHistoryService.getMessages(few.getId(), smallRoom, 0, 50));
        long messagesBig = sqlCount(() -> chatHistoryService.getMessages(many.getId(), bigRoom, 0, 50));
        long historySmall = sqlCount(() -> chatHistoryService.loadHistory(few.getId(), smallRoom));
        long historyBig = sqlCount(() -> chatHistoryService.loadHistory(many.getId(), bigRoom));

        assertThat(chatHistoryService.getMessages(many.getId(), bigRoom, 0, 50).getContent()).hasSize(20);
        assertThat(chatHistoryService.loadHistory(many.getId(), bigRoom)).hasSize(20);
        assertThat(messagesBig).isEqualTo(messagesSmall);
        assertThat(historyBig).isEqualTo(historySmall);
    }
}
