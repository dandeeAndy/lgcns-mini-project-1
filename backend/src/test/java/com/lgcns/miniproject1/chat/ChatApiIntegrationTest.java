package com.lgcns.miniproject1.chat;

import com.lgcns.miniproject1.aiclient.AiChatRequest;
import com.lgcns.miniproject1.aiclient.AiChatStream;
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
import org.springframework.test.web.servlet.MvcResult;
import org.mockito.stubbing.Answer;
import com.jayway.jsonpath.JsonPath;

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
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.asyncDispatch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.request;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * 학습 튜터 API: 질문 중계(SSE) + 대화 기록 저장·조회.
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

    /** 질문하고 SSE 본문 전체를 돌려받는다 (비동기 응답이 끝날 때까지 기다림) */
    private String stream(Member member, String json) throws Exception {
        MvcResult started = mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(member))
                        .accept(MediaType.TEXT_EVENT_STREAM)
                        .contentType(MediaType.APPLICATION_JSON).content(json))
                .andExpect(request().asyncStarted())
                .andReturn();
        started.getAsyncResult(5_000);
        return mockMvc.perform(asyncDispatch(started))
                .andExpect(status().isOk())
                .andExpect(header().string(HttpHeaders.CONTENT_TYPE, org.hamcrest.Matchers.startsWith("text/event-stream")))
                .andReturn().getResponse().getContentAsString(java.nio.charset.StandardCharsets.UTF_8);
    }

    /** SSE 본문에서 이벤트 이름 순서 */
    private static List<String> eventNames(String sse) {
        return sse.lines().filter(l -> l.startsWith("event:")).map(l -> l.substring(6).trim()).toList();
    }

    /** SSE 본문에서 이름이 name인 마지막 이벤트의 data */
    private static String dataOf(String sse, String name) {
        List<String> lines = sse.lines().toList();
        String found = null;
        for (int i = 0; i < lines.size() - 1; i++) {
            if (lines.get(i).equals("event:" + name) && lines.get(i + 1).startsWith("data:")) {
                found = lines.get(i + 1).substring(5);
            }
        }
        assertThat(found).as("event %s in %s", name, sse).isNotNull();
        return found;
    }

    /** 질문하고 대화방 번호를 돌려받는다. roomId 가 null 이면 새 채팅 */
    private long ask(Member member, String question, Long roomId) throws Exception {
        String room = (roomId == null) ? "" : ",\"roomId\":" + roomId;
        String sse = stream(member, "{\"question\":\"" + question + "\"" + room + "}");
        return ((Number) JsonPath.read(dataOf(sse, "done"), "$.roomId")).longValue();
    }

    record Src(long postId, String title, String studyDate) {
    }

    static Src src(long postId, String title, String studyDate) {
        return new Src(postId, title, studyDate);
    }

    /** 가짜 AI가 progress → delta 2개 → done 을 흘려보내는 스트림 (부를 때마다 새로 만든다) */
    static Answer<AiChatStream> done(String answer, List<Src> sources) {
        return inv -> AiChatStream.fromText(sse(answer, sources));
    }

    /** AI 계약대로 done 은 {answer, sources} 만 담는다 */
    static String sse(String answer, List<Src> sources) {
        String srcJson = sources.stream()
                .map(x -> "{\"postId\":" + x.postId() + ",\"title\":\"" + x.title() + "\",\"studyDate\":\"" + x.studyDate() + "\"}")
                .collect(java.util.stream.Collectors.joining(",", "[", "]"));
        int half = answer.length() / 2;
        return "event: progress\ndata: {\"step\":\"generating\",\"message\":\"답을 만드는 중…\"}\n\n"
                + ": ping\n\n"
                + "event: delta\ndata: {\"text\":\"" + answer.substring(0, half) + "\"}\n\n"
                + "event: delta\ndata: {\"text\":\"" + answer.substring(half) + "\"}\n\n"
                + "event: done\ndata: {\"answer\":\"" + answer + "\",\"sources\":" + srcJson + "}\n\n";
    }

    @Test
    @DisplayName("질문 성공: JWT의 회원번호로 AI를 부르고 progress·delta를 그대로 넘긴 뒤, 저장하고 roomId를 더한 done을 보낸다")
    void askSuccess() throws Exception {
        given(aiClient.openChat(anyLong(), anyString(), anyList())).willAnswer(done(
                "12/03 TIL에 정리했어요",
                List.of(src(42L, "JPA 연관관계와 N+1", "2026-12-03"))));

        String sse = stream(me, "{\"question\":\"  내가 N+1 해결법을 뭐라고 정리했지?  \"}");

        assertThat(eventNames(sse)).containsExactly("progress", "delta", "delta", "done"); // ping 은 넘기지 않음
        assertThat(dataOf(sse, "progress")).isEqualTo("{\"step\":\"generating\",\"message\":\"답을 만드는 중…\"}");
        String done = dataOf(sse, "done");
        assertThat((Object) JsonPath.read(done, "$.roomId")).isInstanceOf(Number.class);
        assertThat((String) JsonPath.read(done, "$.answer")).isEqualTo("12/03 TIL에 정리했어요");
        assertThat((Integer) JsonPath.read(done, "$.sources[0].postId")).isEqualTo(42);
        assertThat((String) JsonPath.read(done, "$.sources[0].title")).isEqualTo("JPA 연관관계와 N+1");
        assertThat((String) JsonPath.read(done, "$.sources[0].studyDate")).isEqualTo("2026-12-03");
        assertThat((Object) JsonPath.read(done, "$.toolName")).isNull(); // Tool 태그는 지금 쓰지 않는다
        assertThat(done).doesNotContain("route");

        verify(aiClient).openChat(me.getId(), "내가 N+1 해결법을 뭐라고 정리했지?", List.of()); // 앞뒤 공백 제거, 새 채팅은 앞 대화 없음
        assertThat(chatMessageRepository.count()).isEqualTo(2);
        assertThat(chatRoomRepository.findAll()).singleElement()
                .satisfies(room -> assertThat(room.getTitle()).isEqualTo("내가 N+1 해결법을 뭐라고 정리했지?"));
    }

    @Test
    @DisplayName("스트림 중 오류: AI error 이벤트·done 없이 끝남·깨진 done은 error 이벤트로 알리고 저장하지 않는다")
    void streamErrors() throws Exception {
        String progress = "event: progress\ndata: {\"step\":\"generating\",\"message\":\"답을 만드는 중…\"}\n\n";
        String delta = "event: delta\ndata: {\"text\":\"반쯤 쓴 답\"}\n\n";
        given(aiClient.openChat(anyLong(), anyString(), anyList()))
                .willReturn(AiChatStream.fromText(progress + delta
                        + "event: error\ndata: {\"code\":\"AI_RATE_LIMITED\",\"message\":\"...\"}\n\n"))
                .willReturn(AiChatStream.fromText(progress + "event: error\ndata: {\"code\":\"SOMETHING\",\"message\":\"...\"}\n\n"))
                .willReturn(AiChatStream.fromText(progress + delta)) // done·error 없이 끝남
                .willReturn(AiChatStream.fromText(progress + "event: done\ndata: {not json\n\n"))
                .willReturn(AiChatStream.fromText(progress + "event: done\ndata: {\"answer\":\"\",\"sources\":[]}\n\n"));

        String first = stream(me, "{\"question\":\"안녕\"}");
        assertThat(eventNames(first)).containsExactly("progress", "delta", "error");
        assertThat((String) JsonPath.read(dataOf(first, "error"), "$.code")).isEqualTo("AI_RATE_LIMITED");
        assertThat((String) JsonPath.read(dataOf(first, "error"), "$.message")).isEqualTo("질문이 몰려 잠시 후 다시 시도해 주세요.");

        for (int i = 0; i < 4; i++) {
            String sse = stream(me, "{\"question\":\"안녕\"}");
            assertThat(eventNames(sse)).last().isEqualTo("error");
            assertThat((String) JsonPath.read(dataOf(sse, "error"), "$.code")).isEqualTo("AI_UNAVAILABLE");
            assertThat(sse).doesNotContain("event:done");
        }
        assertThat(chatMessageRepository.count()).isZero();
        assertThat(chatRoomRepository.count()).isZero();
    }

    @Test
    @DisplayName("Accept: text/event-stream 으로 보내도 스트림 전 오류는 공통 JSON으로 온다")
    void errorAsJsonEvenForEventStream() throws Exception {
        mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(me))
                        .accept(MediaType.TEXT_EVENT_STREAM)
                        .contentType(MediaType.APPLICATION_JSON).content("{\"question\":\" \"}"))
                .andExpect(status().isBadRequest())
                .andExpect(header().string(HttpHeaders.CONTENT_TYPE, org.hamcrest.Matchers.startsWith("application/json")))
                .andExpect(jsonPath("$.code").value("INVALID_INPUT"));
        verifyNoInteractions(aiClient);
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
        given(aiClient.openChat(anyLong(), anyString(), anyList())).willAnswer(done("답", List.of()));
        ask(me, "가".repeat(500), null);
        assertThat(chatRoomRepository.findAll().get(0).getTitle()).isEqualTo("가".repeat(30) + "…");
    }

    @Test
    @DisplayName("AI 오류: 503·429를 그대로 공통 형식으로 돌려주고 대화는 저장하지 않는다")
    void aiErrors() throws Exception {
        given(aiClient.openChat(anyLong(), anyString(), anyList())).willThrow(new BusinessException(ErrorCode.AI_UNAVAILABLE));
        mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(me))
                        .contentType(MediaType.APPLICATION_JSON).content("{\"question\":\"안녕\"}"))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.success").value(false))
                .andExpect(jsonPath("$.code").value("AI_UNAVAILABLE"))
                .andExpect(jsonPath("$.message").value("튜터가 지금 답할 수 없어요. 잠시 후 다시 시도해 주세요."));

        // 이미 예외를 던지도록 정해 둔 가짜라 given(aiClient.openChat(..)) 대신 willThrow(..).given(..) 형태로 바꾼다
        willThrow(new BusinessException(ErrorCode.AI_RATE_LIMITED)).given(aiClient).openChat(anyLong(), anyString(), anyList());
        mockMvc.perform(post("/api/chat").header(HttpHeaders.AUTHORIZATION, bearer(me))
                        .contentType(MediaType.APPLICATION_JSON).content("{\"question\":\"안녕\"}"))
                .andExpect(status().isTooManyRequests())
                .andExpect(jsonPath("$.message").value("질문이 몰려 잠시 후 다시 시도해 주세요."));

        assertThat(chatMessageRepository.count()).isZero();
        assertThat(chatRoomRepository.count()).isZero(); // 첫 질문이 실패하면 대화방도 안 생김
    }

    @Test
    @DisplayName("지난 대화: 내 것만, 오래된 것부터, 출처까지 다시 보여 준다(Tool 이름은 늘 null)")
    void messages() throws Exception {
        given(aiClient.openChat(anyLong(), anyString(), anyList()))
                .willAnswer(done("답1", List.of(src(42L, "글", "2026-12-03"))))
                .willAnswer(done("답2", List.of()))
                .willAnswer(done("남의 답", List.of()));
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
                .andExpect(jsonPath("$.data.content[3].toolName").value(org.hamcrest.Matchers.nullValue()))
                .andExpect(jsonPath("$.data.content[0].createdAt").exists());
    }

    @Test
    @DisplayName("지난 대화 페이징: page 0이 최근 것, page 1이 그 이전")
    void messagesPaging() throws Exception {
        given(aiClient.openChat(anyLong(), anyString(), anyList())).willAnswer(done("답", List.of()));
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
        given(aiClient.openChat(anyLong(), anyString(), anyList())).willAnswer(done("답", List.of()));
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
        given(aiClient.openChat(anyLong(), anyString(), anyList())).willAnswer(done("답", List.of()));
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
        given(aiClient.openChat(anyLong(), anyString(), anyList()))
                .willAnswer(done("답1", List.of()))
                .willAnswer(done("다른 방 답", List.of()))
                .willAnswer(done("답2", List.of()))
                .willAnswer(done("답3", List.of()));
        long room = ask(me, "질문1", null);
        ask(me, "다른 방 질문", null);
        ask(me, "질문2", room);
        ask(me, "질문3", room);

        org.mockito.ArgumentCaptor<List<AiChatRequest.HistoryMessage>> captor = org.mockito.ArgumentCaptor.captor();
        verify(aiClient, org.mockito.Mockito.times(4)).openChat(anyLong(), anyString(), captor.capture());
        assertThat(captor.getAllValues().get(1)).isEmpty(); // 새 채팅
        assertThat(captor.getAllValues().get(3)).containsExactly(
                new AiChatRequest.HistoryMessage("user", "질문1"),
                new AiChatRequest.HistoryMessage("assistant", "답1"),
                new AiChatRequest.HistoryMessage("user", "질문2"),
                new AiChatRequest.HistoryMessage("assistant", "답2"));
    }

    @Test
    @DisplayName("앞 대화: 그 방의 질문·답을 안전 상한 안에서 모두 보내고, 글자 수 상한을 넘으면 오래된 질문·답부터 뺀다")
    void historyLimits() throws Exception {
        given(aiClient.openChat(anyLong(), anyString(), anyList()))
                .willAnswer(done("짧은 답", List.of()));
        long room = ask(me, "첫 질문", null);
        for (int i = 2; i <= 12; i++) {
            ask(me, "질문" + i, room); // 12번 주고받아 24줄 (예전 상한 20줄보다 많다)
        }
        org.mockito.Mockito.clearInvocations(aiClient);
        ask(me, "마지막", room);
        org.mockito.ArgumentCaptor<List<AiChatRequest.HistoryMessage>> captor = org.mockito.ArgumentCaptor.captor();
        verify(aiClient).openChat(anyLong(), anyString(), captor.capture());
        List<AiChatRequest.HistoryMessage> sent = captor.getValue();
        assertThat(sent).hasSize(24); // 24줄 모두
        assertThat(sent.get(0)).isEqualTo(new AiChatRequest.HistoryMessage("user", "첫 질문"));
        assertThat(sent.get(23)).isEqualTo(new AiChatRequest.HistoryMessage("assistant", "짧은 답"));

        // 긴 답(50,000자)이 쌓여 글자 수 상한(120,000자)을 넘으면 오래된 질문·답부터 뺀다
        given(aiClient.openChat(anyLong(), anyString(), anyList()))
                .willAnswer(done("가".repeat(50_000), List.of()));
        long longRoom = ask(me, "긴 답 방", null);
        ask(me, "두 번째", longRoom);
        ask(me, "세 번째", longRoom); // 답 3개 = 150,000자
        org.mockito.Mockito.clearInvocations(aiClient);
        ask(me, "네 번째", longRoom);
        verify(aiClient).openChat(anyLong(), anyString(), captor.capture());
        List<AiChatRequest.HistoryMessage> trimmed = captor.getValue();
        assertThat(trimmed.stream().mapToInt(h -> h.content().length()).sum())
                .isLessThanOrEqualTo(ChatHistoryService.HISTORY_MAX_CHARS);
        assertThat(trimmed.get(0)).isEqualTo(new AiChatRequest.HistoryMessage("user", "두 번째")); // 첫 질문·답이 빠지고 질문부터
        assertThat(trimmed).hasSize(4);
    }

    @Test
    @DisplayName("AI의 done에 모르는 칸(예: 예전 route)이 와도 무시하고 정상 처리한다")
    void doneWithUnknownField() throws Exception {
        given(aiClient.openChat(anyLong(), anyString(), anyList())).willAnswer(inv -> AiChatStream.fromText(
                "event: done\ndata: {\"answer\":\"답\",\"sources\":[],\"route\":[\"tool:my_recent_tils\"]}\n\n"));
        String sse = stream(me, "{\"question\":\"안녕\"}");
        String done = dataOf(sse, "done");
        assertThat((String) JsonPath.read(done, "$.answer")).isEqualTo("답");
        assertThat((Object) JsonPath.read(done, "$.toolName")).isNull();
        assertThat(done).doesNotContain("route");
    }
}
