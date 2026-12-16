package com.lgcns.miniproject1.chat;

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
    JwtTokenProvider jwtTokenProvider;

    @MockitoBean
    AiClient aiClient;

    Member me;
    Member other;

    @BeforeEach
    void setUp() {
        chatMessageRepository.deleteAll();
        memberRepository.deleteAll();
        me = memberRepository.save(Member.builder().username("lemon01").email("lemon@test.com")
                .password("$2a$10$hash").nickname("레몬").build());
        other = memberRepository.save(Member.builder().username("other01").email("other@test.com")
                .password("$2a$10$hash").nickname("다른사람").build());
    }

    private String bearer(Member member) {
        return "Bearer " + jwtTokenProvider.createToken(member.getId(), member.getUsername(), Role.ROLE_USER);
    }

    private void ask(Member member, String question) throws Exception {
        mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(member))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"question\":\"" + question + "\"}"))
                .andExpect(status().isOk());
    }

    @Test
    @DisplayName("질문 성공: JWT의 회원번호로 AI를 부르고, 답·출처·Tool 이름을 돌려주며 질문·답 2줄을 저장")
    void askSuccess() throws Exception {
        given(aiClient.chat(anyLong(), anyString())).willReturn(new AiChatResponse(
                "12/03 TIL에 정리했어요",
                List.of(new AiChatResponse.Source(42L, "JPA 연관관계와 N+1", "2026-12-03")),
                List.of("rag", "tool:my_recent_tils")));

        mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(me))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"question\":\"  내가 N+1 해결법을 뭐라고 정리했지?  \"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.data.answer").value("12/03 TIL에 정리했어요"))
                .andExpect(jsonPath("$.data.sources[0].postId").value(42))
                .andExpect(jsonPath("$.data.sources[0].title").value("JPA 연관관계와 N+1"))
                .andExpect(jsonPath("$.data.sources[0].studyDate").value("2026-12-03"))
                .andExpect(jsonPath("$.data.toolName").value("내 TIL 목록 조회"))
                .andExpect(jsonPath("$.data.route").doesNotExist());

        verify(aiClient).chat(me.getId(), "내가 N+1 해결법을 뭐라고 정리했지?"); // 앞뒤 공백 제거
        assertThat(chatMessageRepository.count()).isEqualTo(2);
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
        given(aiClient.chat(anyLong(), anyString())).willReturn(new AiChatResponse("답", List.of(), List.of("rag")));
        ask(me, "가".repeat(500));
    }

    @Test
    @DisplayName("AI 오류: 503·429를 그대로 공통 형식으로 돌려주고 대화는 저장하지 않는다")
    void aiErrors() throws Exception {
        given(aiClient.chat(anyLong(), anyString())).willThrow(new BusinessException(ErrorCode.AI_UNAVAILABLE));
        mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(me))
                        .contentType(MediaType.APPLICATION_JSON).content("{\"question\":\"안녕\"}"))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.success").value(false))
                .andExpect(jsonPath("$.code").value("AI_UNAVAILABLE"))
                .andExpect(jsonPath("$.message").value("튜터가 지금 답할 수 없어요. 잠시 후 다시 시도해 주세요."));

        // 이미 예외를 던지도록 정해 둔 가짜라 given(aiClient.chat(..)) 대신 willThrow(..).given(..) 형태로 바꾼다
        willThrow(new BusinessException(ErrorCode.AI_RATE_LIMITED)).given(aiClient).chat(anyLong(), anyString());
        mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(me))
                        .contentType(MediaType.APPLICATION_JSON).content("{\"question\":\"안녕\"}"))
                .andExpect(status().isTooManyRequests())
                .andExpect(jsonPath("$.message").value("질문이 몰려 잠시 후 다시 시도해 주세요."));

        assertThat(chatMessageRepository.count()).isZero();
    }

    @Test
    @DisplayName("지난 대화: 내 것만, 오래된 것부터, 출처·Tool 이름까지 다시 보여 준다")
    void messages() throws Exception {
        given(aiClient.chat(anyLong(), anyString()))
                .willReturn(new AiChatResponse("답1", List.of(new AiChatResponse.Source(42L, "글", "2026-12-03")), List.of("rag")))
                .willReturn(new AiChatResponse("답2", List.of(), List.of("tool:my_til_count_by_category")))
                .willReturn(new AiChatResponse("남의 답", List.of(), List.of("rag")));
        ask(me, "질문1");
        ask(me, "질문2");
        ask(other, "남의 질문");

        mockMvc.perform(get("/api/chat/messages").header(HttpHeaders.AUTHORIZATION, bearer(me)))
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
        given(aiClient.chat(anyLong(), anyString())).willReturn(new AiChatResponse("답", List.of(), List.of()));
        ask(me, "질문1");
        ask(me, "질문2");

        mockMvc.perform(get("/api/chat/messages?page=0&size=2").header(HttpHeaders.AUTHORIZATION, bearer(me)))
                .andExpect(jsonPath("$.data.content[*].content", contains("질문2", "답")))
                .andExpect(jsonPath("$.data.totalPages").value(2))
                .andExpect(jsonPath("$.data.last").value(false));
        mockMvc.perform(get("/api/chat/messages?page=1&size=2").header(HttpHeaders.AUTHORIZATION, bearer(me)))
                .andExpect(jsonPath("$.data.content[*].content", contains("질문1", "답")))
                .andExpect(jsonPath("$.data.last").value(true));
    }

    @Test
    @DisplayName("대화가 없으면 빈 목록, 잘못된 page·size는 400, 토큰 없으면 401")
    void messagesEdgeCases() throws Exception {
        mockMvc.perform(get("/api/chat/messages").header(HttpHeaders.AUTHORIZATION, bearer(me)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.content").isEmpty())
                .andExpect(jsonPath("$.data.totalElements").value(0));

        for (String q : List.of("page=-1", "size=0", "size=101", "page=abc")) {
            mockMvc.perform(get("/api/chat/messages?" + q).header(HttpHeaders.AUTHORIZATION, bearer(me)))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.code").value("INVALID_INPUT"));
        }

        mockMvc.perform(get("/api/chat/messages")).andExpect(status().isUnauthorized());
        mockMvc.perform(post("/api/chat").contentType(MediaType.APPLICATION_JSON).content("{\"question\":\"q\"}"))
                .andExpect(status().isUnauthorized());
        verifyNoInteractions(aiClient);
    }
}
