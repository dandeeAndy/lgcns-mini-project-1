package com.lgcns.miniproject1.chat;

import com.lgcns.miniproject1.aiclient.AiChatRequest;
import com.lgcns.miniproject1.aiclient.AiChatResponse;
import com.lgcns.miniproject1.aiclient.AiClient;
import com.lgcns.miniproject1.exception.BusinessException;
import com.lgcns.miniproject1.exception.ErrorCode;
import com.lgcns.miniproject1.member.Member;
import com.lgcns.miniproject1.member.MemberRepository;
import com.lgcns.miniproject1.member.Role;
import com.lgcns.miniproject1.security.JwtTokenProvider;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.contains;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.BDDMockito.given;
import static org.mockito.BDDMockito.willThrow;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * 학습 튜터 API: 질문 중계 + 대화 기록 저장·조회.
 * AI 서비스는 @MockitoBean으로 가짜를 넣는다 (CLAUDE.md 6.2: 테스트에서 AI 서비스를 부르지 않는다).
 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:chattest;MODE=MariaDB;DB_CLOSE_DELAY=-1",
        "spring.datasource.driver-class-name=org.h2.Driver",
        "spring.datasource.username=sa",
        "spring.datasource.password=",
        "spring.jpa.hibernate.ddl-auto=create-drop",
        "jwt.secret=test-only-secret-key-for-junit-0123456789abcdef",
        "jwt.expiration-minutes=60",
        "app.cors.allowed-origins=http://localhost:3000"
})
@AutoConfigureMockMvc
class ChatApiIntegrationTest {

    @Autowired
    MockMvc mockMvc;

    @Autowired
    MemberRepository memberRepository;

    @Autowired
    ChatMessageRepository chatMessageRepository;

    @Autowired
    ChatRoomRepository chatRoomRepository;

    @Autowired
    JwtTokenProvider jwtTokenProvider;

    @MockitoBean
    AiClient aiClient;

    Member me;
    Member other;

    @BeforeEach
    void setUp() {
        chatMessageRepository.deleteAll();
        chatRoomRepository.deleteAll();
        memberRepository.deleteAll();
        me = memberRepository.save(Member.builder().username("lemon01").email("lemon@test.com")
                .password("$2a$10$hash").nickname("레몬").build());
        other = memberRepository.save(Member.builder().username("other01").email("other@test.com")
                .password("$2a$10$hash").nickname("다른사람").build());
    }

    private String bearer(Member member) {
        return "Bearer " + jwtTokenProvider.createToken(member.getId(), member.getUsername(), Role.ROLE_USER);
    }

    /** 질문하고 대화방 번호를 돌려받는다. roomId 가 null 이면 새 채팅 */
    private long ask(Member member, String question, Long roomId) throws Exception {
        String room = (roomId == null) ? "" : ",\"roomId\":" + roomId;
        String body = mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(member))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"question\":\"" + question + "\"" + room + "}"))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        return ((Number) com.jayway.jsonpath.JsonPath.read(body, "$.data.roomId")).longValue();
    }

    @Test
    @DisplayName("질문 성공: JWT의 회원번호로 AI를 부르고, 답·출처·Tool 이름을 돌려주며 질문·답 2줄을 저장")
    void askSuccess() throws Exception {
        given(aiClient.chat(anyLong(), anyString(), anyList())).willReturn(new AiChatResponse(
                "12/03 TIL에 정리했어요",
                List.of(new AiChatResponse.Source(42L, "JPA 연관관계와 N+1", "2026-12-03")),
                List.of("rag", "tool:my_recent_tils")));

        mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(me))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"question\":\"  내가 N+1 해결법을 뭐라고 정리했지?  \"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.data.roomId").isNumber())
                .andExpect(jsonPath("$.data.answer").value("12/03 TIL에 정리했어요"))
                .andExpect(jsonPath("$.data.sources[0].postId").value(42))
                .andExpect(jsonPath("$.data.sources[0].title").value("JPA 연관관계와 N+1"))
                .andExpect(jsonPath("$.data.sources[0].studyDate").value("2026-12-03"))
                .andExpect(jsonPath("$.data.toolName").value("내 TIL 목록 조회"))
                .andExpect(jsonPath("$.data.route").doesNotExist());

        verify(aiClient).chat(me.getId(), "내가 N+1 해결법을 뭐라고 정리했지?", List.of()); // 앞뒤 공백 제거, 새 채팅은 앞 대화 없음
        assertThat(chatMessageRepository.count()).isEqualTo(2);
        assertThat(chatRoomRepository.findAll()).singleElement()
                .satisfies(room -> assertThat(room.getTitle()).isEqualTo("내가 N+1 해결법을 뭐라고 정리했지?"));
    }

    @Test
    @DisplayName("빈 질문·공백만·500자 초과·질문 칸 없음: AI를 부르지 않고 400")
    void invalidQuestion() throws Exception {
        for (String body : List.of("{\"question\":\"\"}", "{\"question\":\"   \"}",
                "{\"question\":\"" + "가".repeat(501) + "\"}", "{}")) {
            mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(me))
                            .contentType(MediaType.APPLICATION_JSON).content(body))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.code").value("INVALID_INPUT"))
                    .andExpect(jsonPath("$.data.errors.question").value("질문을 1~500자로 입력해 주세요."));
        }
        verifyNoInteractions(aiClient);
        assertThat(chatMessageRepository.count()).isZero();
    }

    @Test
    @DisplayName("500자 정확히는 통과")
    void exactly500() throws Exception {
        given(aiClient.chat(anyLong(), anyString(), anyList())).willReturn(new AiChatResponse("답", List.of(), List.of("rag")));
        ask(me, "가".repeat(500), null);
        assertThat(chatRoomRepository.findAll().get(0).getTitle()).isEqualTo("가".repeat(30) + "…");
    }

    @Test
    @DisplayName("AI 오류: 503·429를 그대로 공통 형식으로 돌려주고 대화는 저장하지 않는다")
    void aiErrors() throws Exception {
        given(aiClient.chat(anyLong(), anyString(), anyList())).willThrow(new BusinessException(ErrorCode.AI_UNAVAILABLE));
        mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(me))
                        .contentType(MediaType.APPLICATION_JSON).content("{\"question\":\"안녕\"}"))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.success").value(false))
                .andExpect(jsonPath("$.code").value("AI_UNAVAILABLE"))
                .andExpect(jsonPath("$.message").value("튜터가 지금 답할 수 없어요. 잠시 후 다시 시도해 주세요."));

        // 이미 예외를 던지도록 정해 둔 가짜라 given(aiClient.chat(..)) 대신 willThrow(..).given(..) 형태로 바꾼다
        willThrow(new BusinessException(ErrorCode.AI_RATE_LIMITED)).given(aiClient).chat(anyLong(), anyString(), anyList());
        mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(me))
                        .contentType(MediaType.APPLICATION_JSON).content("{\"question\":\"안녕\"}"))
                .andExpect(status().isTooManyRequests())
                .andExpect(jsonPath("$.message").value("질문이 몰려 잠시 후 다시 시도해 주세요."));

        assertThat(chatMessageRepository.count()).isZero();
        assertThat(chatRoomRepository.count()).isZero(); // 첫 질문이 실패하면 대화방도 안 생김
    }

    @Test
    @DisplayName("지난 대화: 내 것만, 오래된 것부터, 출처·Tool 이름까지 다시 보여 준다")
    void messages() throws Exception {
        given(aiClient.chat(anyLong(), anyString(), anyList()))
                .willReturn(new AiChatResponse("답1", List.of(new AiChatResponse.Source(42L, "글", "2026-12-03")), List.of("rag")))
                .willReturn(new AiChatResponse("답2", List.of(), List.of("tool:my_til_count_by_category")))
                .willReturn(new AiChatResponse("남의 답", List.of(), List.of("rag")));
        long room = ask(me, "질문1", null);
        assertThat(ask(me, "질문2", room)).isEqualTo(room); // 같은 방에 이어서
        ask(other, "남의 질문", null);

        mockMvc.perform(get("/api/chat/messages?roomId=" + room).header(HttpHeaders.AUTHORIZATION, bearer(me)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.totalElements").value(4))
                .andExpect(jsonPath("$.data.page").value(0))
                .andExpect(jsonPath("$.data.content[*].content", contains("질문1", "답1", "질문2", "답2")))
                .andExpect(jsonPath("$.data.content[*].role", contains("USER", "ASSISTANT", "USER", "ASSISTANT")))
                .andExpect(jsonPath("$.data.content[1].sources[0].postId").value(42))
                .andExpect(jsonPath("$.data.content[0].sources").isEmpty())
                .andExpect(jsonPath("$.data.content[3].toolName").value("과목별 TIL 개수"))
                .andExpect(jsonPath("$.data.content[0].createdAt").exists());
    }

    @Test
    @DisplayName("지난 대화 페이징: page 0이 최근 것, page 1이 그 이전")
    void messagesPaging() throws Exception {
        given(aiClient.chat(anyLong(), anyString(), anyList())).willReturn(new AiChatResponse("답", List.of(), List.of()));
        long room = ask(me, "질문1", null);
        ask(me, "질문2", room);

        mockMvc.perform(get("/api/chat/messages?roomId=" + room + "&page=0&size=2").header(HttpHeaders.AUTHORIZATION, bearer(me)))
                .andExpect(jsonPath("$.data.content[*].content", contains("질문2", "답")))
                .andExpect(jsonPath("$.data.totalPages").value(2))
                .andExpect(jsonPath("$.data.last").value(false));
        mockMvc.perform(get("/api/chat/messages?roomId=" + room + "&page=1&size=2").header(HttpHeaders.AUTHORIZATION, bearer(me)))
                .andExpect(jsonPath("$.data.content[*].content", contains("질문1", "답")))
                .andExpect(jsonPath("$.data.last").value(true));
    }

    @Test
    @DisplayName("채팅 목록: 내 방만, 최근에 대화한 방이 위로, 제목은 첫 질문")
    void rooms() throws Exception {
        given(aiClient.chat(anyLong(), anyString(), anyList())).willReturn(new AiChatResponse("답", List.of(), List.of()));
        long first = ask(me, "첫 번째 방 질문", null);
        long second = ask(me, "두 번째 방 질문", null);
        ask(other, "남의 방", null);
        Thread.sleep(5);
        ask(me, "첫 번째 방에 이어서", first); // 첫 번째 방이 다시 맨 위로

        mockMvc.perform(get("/api/chat/rooms").header(HttpHeaders.AUTHORIZATION, bearer(me)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.totalElements").value(2))
                .andExpect(jsonPath("$.data.content[*].id", contains((int) first, (int) second)))
                .andExpect(jsonPath("$.data.content[0].title").value("첫 번째 방 질문"))
                .andExpect(jsonPath("$.data.content[0].lastMessageAt").exists());
    }

    @Test
    @DisplayName("남의 방·없는 방으로 질문하면 AI를 부르지 않고 404, 남의 방 기록도 404")
    void otherRoom() throws Exception {
        given(aiClient.chat(anyLong(), anyString(), anyList())).willReturn(new AiChatResponse("답", List.of(), List.of()));
        long othersRoom = ask(other, "남의 질문", null);
        org.mockito.Mockito.clearInvocations(aiClient);

        for (long roomId : new long[]{othersRoom, 999_999L}) {
            mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(me))
                            .contentType(MediaType.APPLICATION_JSON)
                            .content("{\"question\":\"끼어들기\",\"roomId\":" + roomId + "}"))
                    .andExpect(status().isNotFound())
                    .andExpect(jsonPath("$.code").value("CHAT_ROOM_NOT_FOUND"));
            mockMvc.perform(get("/api/chat/messages?roomId=" + roomId).header(HttpHeaders.AUTHORIZATION, bearer(me)))
                    .andExpect(status().isNotFound());
        }
        verifyNoInteractions(aiClient);
        assertThat(chatMessageRepository.count()).isEqualTo(2); // 남의 방에 아무것도 안 붙음
    }

    @Test
    @DisplayName("대화방이 없으면 빈 목록, roomId 빠짐·잘못된 page·size는 400, 토큰 없으면 401")
    void edgeCases() throws Exception {
        mockMvc.perform(get("/api/chat/rooms").header(HttpHeaders.AUTHORIZATION, bearer(me)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.content").isEmpty())
                .andExpect(jsonPath("$.data.totalElements").value(0));

        for (String q : List.of("/api/chat/messages", "/api/chat/messages?roomId=abc",
                "/api/chat/rooms?page=-1", "/api/chat/rooms?size=0", "/api/chat/rooms?size=101",
                "/api/chat/messages?roomId=1&size=101")) {
            mockMvc.perform(get(q).header(HttpHeaders.AUTHORIZATION, bearer(me)))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.code").value("INVALID_INPUT"));
        }
        mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(me))
                        .contentType(MediaType.APPLICATION_JSON).content("{\"question\":\"q\",\"roomId\":\"abc\"}"))
                .andExpect(status().isBadRequest());

        mockMvc.perform(get("/api/chat/rooms")).andExpect(status().isUnauthorized());
        mockMvc.perform(get("/api/chat/messages?roomId=1")).andExpect(status().isUnauthorized());
        mockMvc.perform(post("/api/chat").contentType(MediaType.APPLICATION_JSON).content("{\"question\":\"q\"}"))
                .andExpect(status().isUnauthorized());
        verifyNoInteractions(aiClient);
    }

    @Test
    @DisplayName("이어서 물으면 같은 방의 앞 대화(오래된 것부터, user·assistant)를 AI에 함께 보낸다. 다른 방 대화는 안 섞임")
    void sendsHistory() throws Exception {
        given(aiClient.chat(anyLong(), anyString(), anyList()))
                .willReturn(new AiChatResponse("답1", List.of(), List.of()))
                .willReturn(new AiChatResponse("다른 방 답", List.of(), List.of()))
                .willReturn(new AiChatResponse("답2", List.of(), List.of()))
                .willReturn(new AiChatResponse("답3", List.of(), List.of()));
        long room = ask(me, "질문1", null);
        ask(me, "다른 방 질문", null);
        ask(me, "질문2", room);
        ask(me, "질문3", room);

        org.mockito.ArgumentCaptor<List<AiChatRequest.HistoryMessage>> captor = org.mockito.ArgumentCaptor.captor();
        verify(aiClient, org.mockito.Mockito.times(4)).chat(anyLong(), anyString(), captor.capture());
        assertThat(captor.getAllValues().get(1)).isEmpty(); // 새 채팅
        assertThat(captor.getAllValues().get(3)).containsExactly(
                new AiChatRequest.HistoryMessage("user", "질문1"),
                new AiChatRequest.HistoryMessage("assistant", "답1"),
                new AiChatRequest.HistoryMessage("user", "질문2"),
                new AiChatRequest.HistoryMessage("assistant", "답2"));
    }

    @Test
    @DisplayName("앞 대화는 최근 20줄까지, 글자 수가 많으면 오래된 질문·답부터 뺀다")
    void historyLimits() throws Exception {
        given(aiClient.chat(anyLong(), anyString(), anyList()))
                .willReturn(new AiChatResponse("짧은 답", List.of(), List.of()));
        long room = ask(me, "첫 질문", null);
        for (int i = 2; i <= 12; i++) {
            ask(me, "질문" + i, room); // 12번 주고받아 24줄
        }
        org.mockito.Mockito.clearInvocations(aiClient);
        ask(me, "마지막", room);
        org.mockito.ArgumentCaptor<List<AiChatRequest.HistoryMessage>> captor = org.mockito.ArgumentCaptor.captor();
        verify(aiClient).chat(anyLong(), anyString(), captor.capture());
        List<AiChatRequest.HistoryMessage> sent = captor.getValue();
        assertThat(sent).hasSize(20);
        assertThat(sent.get(0)).isEqualTo(new AiChatRequest.HistoryMessage("user", "질문3"));

        // 긴 답이 쌓이면 글자 수 상한(6000자) 안으로 줄인다
        given(aiClient.chat(anyLong(), anyString(), anyList()))
                .willReturn(new AiChatResponse("가".repeat(2500), List.of(), List.of()));
        long longRoom = ask(me, "긴 답 방", null);
        ask(me, "두 번째", longRoom);
        ask(me, "세 번째", longRoom);
        org.mockito.Mockito.clearInvocations(aiClient);
        ask(me, "네 번째", longRoom);
        verify(aiClient).chat(anyLong(), anyString(), captor.capture());
        List<AiChatRequest.HistoryMessage> trimmed = captor.getValue();
        assertThat(trimmed.stream().mapToInt(h -> h.content().length()).sum()).isLessThanOrEqualTo(6000);
        assertThat(trimmed.get(0).role()).isEqualTo("user"); // 질문부터 시작
        assertThat(trimmed).hasSize(4);
    }
}
