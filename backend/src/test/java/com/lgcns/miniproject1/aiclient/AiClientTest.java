package com.lgcns.miniproject1.aiclient;

import com.lgcns.miniproject1.exception.BusinessException;
import com.lgcns.miniproject1.exception.ErrorCode;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.web.client.RestClientException;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.List;
import java.util.concurrent.atomic.AtomicReference;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

/**
 * AiClient를 진짜 HTTP로 검사한다. 테스트 안에서 작은 가짜 AI 서버(JDK HttpServer)를 띄워
 * 정상 SSE 답·오류 코드·느린 응답을 흉내 낸다. 실제 AI 서비스와 OpenAI는 부르지 않는다.
 */
class AiClientTest {

    private static final String TOKEN = "test-internal-token";

    private HttpServer server;
    private AiClient client;

    // 가짜 서버가 마지막으로 받은 요청
    private final AtomicReference<String> lastPath = new AtomicReference<>();
    private final AtomicReference<String> lastMethod = new AtomicReference<>();
    private final AtomicReference<String> lastToken = new AtomicReference<>();
    private final AtomicReference<String> lastBody = new AtomicReference<>();
    private final AtomicReference<String> lastContentLength = new AtomicReference<>();

    // 가짜 서버가 돌려줄 응답
    private volatile int status = 200;
    private volatile String body = "";
    private volatile long delayMillis = 0;
    private volatile String contentType = "application/json";
    private volatile long pauseAfterBodyMillis = 0;

    @BeforeEach
    void startFakeAiServer() throws IOException {
        server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/", this::handle);
        server.start();
        String baseUrl = "http://127.0.0.1:" + server.getAddress().getPort();
        client = new AiClient(baseUrl, TOKEN, Duration.ofMillis(800), Duration.ofMillis(800), Duration.ofMillis(800));
    }

    @AfterEach
    void stop() {
        server.stop(0);
    }

    private void handle(HttpExchange ex) throws IOException {
        lastPath.set(ex.getRequestURI().getPath());
        lastMethod.set(ex.getRequestMethod());
        lastToken.set(ex.getRequestHeaders().getFirst("X-Internal-Token"));
        lastContentLength.set(ex.getRequestHeaders().getFirst("Content-Length"));
        lastBody.set(new String(ex.getRequestBody().readAllBytes(), StandardCharsets.UTF_8));
        if (delayMillis > 0) {
            try {
                Thread.sleep(delayMillis);
            } catch (InterruptedException ignored) {
                Thread.currentThread().interrupt();
            }
        }
        byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
        ex.getResponseHeaders().add("Content-Type", contentType);
        if (pauseAfterBodyMillis > 0) {
            // 스트림처럼: 길이를 정하지 않고(chunked) 보낸 뒤 한동안 멈춘다
            ex.sendResponseHeaders(status, 0);
            ex.getResponseBody().write(bytes);
            ex.getResponseBody().flush();
            try {
                Thread.sleep(pauseAfterBodyMillis);
            } catch (InterruptedException ignored) {
                Thread.currentThread().interrupt();
            }
            ex.close();
            return;
        }
        ex.sendResponseHeaders(status, status == 204 || bytes.length == 0 ? -1 : bytes.length);
        if (bytes.length > 0 && status != 204) {
            ex.getResponseBody().write(bytes);
        }
        ex.close();
    }

    private void respond(int status, String body) {
        this.status = status;
        this.body = body;
    }

    private static final String SSE = """
            event: progress
            data: {"step":"generating","message":"답을 만드는 중…"}

            : ping

            event: delta
            data: {"text":"12/03 TIL에 "}

            event:delta
            data:{"text":"정리했어요"}

            event: done
            data: {"answer":"12/03 TIL에 정리했어요","sources":[{"postId":42,"title":"JPA 연관관계와 N+1","studyDate":"2026-12-03"}]}

            """;

    @Test
    @DisplayName("질문: 내부 토큰·memberId·question·history를 Content-Length와 함께 보내고, SSE 이벤트를 차례로 읽는다 (ping 줄은 건너뜀)")
    void chatSuccess() throws Exception {
        contentType = "text/event-stream";
        respond(200, SSE);

        try (AiChatStream stream = client.openChat(7L, "N+1 해결법?", List.of(
                new AiChatRequest.HistoryMessage("user", "N+1이 뭐야?"),
                new AiChatRequest.HistoryMessage("assistant", "쿼리가 N번 더 나가는 문제예요.")))) {
            assertThat(lastMethod.get()).isEqualTo("POST");
            assertThat(lastPath.get()).isEqualTo("/internal/chat");
            assertThat(lastToken.get()).isEqualTo(TOKEN);
            assertThat(lastBody.get()).contains("\"memberId\":7").contains("\"question\":\"N+1 해결법?\"")
                    .contains("\"history\":[{\"role\":\"user\",\"content\":\"N+1이 뭐야?\"},{\"role\":\"assistant\",\"content\":\"쿼리가 N번 더 나가는 문제예요.\"}]");
            // 본문을 나눠 보내지(chunked) 않고 길이를 알려 준다
            assertThat(lastContentLength.get()).isEqualTo(String.valueOf(lastBody.get().getBytes(StandardCharsets.UTF_8).length));

            assertThat(stream.next()).isEqualTo(new AiChatEvent("progress", "{\"step\":\"generating\",\"message\":\"답을 만드는 중…\"}"));
            assertThat(stream.next()).isEqualTo(new AiChatEvent("delta", "{\"text\":\"12/03 TIL에 \"}"));
            assertThat(stream.next()).isEqualTo(new AiChatEvent("delta", "{\"text\":\"정리했어요\"}")); // 콜론 뒤 공백 없어도 됨
            assertThat(stream.next().name()).isEqualTo("done");
            assertThat(stream.next()).isNull(); // 스트림 끝
        }
    }

    @Test
    @DisplayName("질문: 스트림을 열기 전 429는 AI_RATE_LIMITED, 400은 INVALID_INPUT")
    void chatClientErrors() {
        respond(429, "{\"code\":\"AI_RATE_LIMITED\",\"message\":\"...\"}");
        assertThatThrownBy(() -> client.openChat(1L, "q", List.of()))
                .isInstanceOf(BusinessException.class)
                .extracting("errorCode").isEqualTo(ErrorCode.AI_RATE_LIMITED);

        respond(400, "{\"code\":\"QUESTION_TOO_LONG\",\"message\":\"...\"}");
        assertThatThrownBy(() -> client.openChat(1L, "q", List.of()))
                .extracting("errorCode").isEqualTo(ErrorCode.INVALID_INPUT);
    }

    @Test
    @DisplayName("질문: 토큰 불일치(401)·없는 경로(404)·서버 오류(500·503)는 모두 AI_UNAVAILABLE")
    void chatServerErrors() {
        for (int code : List.of(401, 404, 405, 500, 503)) {
            respond(code, "{\"code\":\"X\",\"message\":\"...\"}");
            assertThatThrownBy(() -> client.openChat(1L, "q", List.of()))
                    .as("status %d", code)
                    .extracting("errorCode").isEqualTo(ErrorCode.AI_UNAVAILABLE);
        }
    }

    @Test
    @DisplayName("질문: 응답 헤더가 늦거나 AI 서비스가 꺼져 있으면 AI_UNAVAILABLE")
    void chatUnavailable() {
        delayMillis = 1500; // 이벤트 대기 800ms보다 길게
        respond(200, SSE);
        assertThatThrownBy(() -> client.openChat(1L, "q", List.of())).extracting("errorCode").isEqualTo(ErrorCode.AI_UNAVAILABLE);
        delayMillis = 0;

        server.stop(0); // 서버가 꺼진 상태
        assertThatThrownBy(() -> client.openChat(1L, "q", List.of())).extracting("errorCode").isEqualTo(ErrorCode.AI_UNAVAILABLE);
    }

    @Test
    @DisplayName("질문: 스트림을 연 뒤 이벤트 사이가 너무 길면 SocketTimeoutException (ChatService가 error 이벤트로 바꿈)")
    void chatIdleTimeout() throws Exception {
        contentType = "text/event-stream";
        respond(200, "event: progress\ndata: {\"step\":\"generating\",\"message\":\"...\"}\n\n");
        pauseAfterBodyMillis = 1500; // 첫 이벤트 뒤 아무것도 안 보냄

        try (AiChatStream stream = client.openChat(1L, "q", List.of())) {
            assertThat(stream.next().name()).isEqualTo("progress");
            assertThatThrownBy(stream::next).isInstanceOf(java.net.SocketTimeoutException.class);
        }
    }

    @Test
    @DisplayName("색인: 계약대로 보내고 204면 정상, 실패하면 RestClientException (부르는 쪽이 로그만 남김)")
    void index() {
        respond(204, "");
        client.index(new AiIndexRequest(42L, 7L, "JPA 연관관계와 N+1", "DB", "2026-12-03", "## 문제\n..."));
        assertThat(lastPath.get()).isEqualTo("/internal/index");
        assertThat(lastToken.get()).isEqualTo(TOKEN);
        assertThat(lastBody.get()).contains("\"postId\":42", "\"memberId\":7", "\"category\":\"DB\"",
                "\"studyDate\":\"2026-12-03\"");

        respond(503, "{\"code\":\"AI_UNAVAILABLE\",\"message\":\"...\"}");
        assertThatThrownBy(() -> client.index(new AiIndexRequest(1L, 1L, "t", "DB", "2026-12-03", "c")))
                .isInstanceOf(RestClientException.class);
    }

    @Test
    @DisplayName("색인 삭제: DELETE /internal/index/{postId}, 실패하면 RestClientException")
    void deleteIndex() {
        respond(204, "");
        client.deleteIndex(42L);
        assertThat(lastMethod.get()).isEqualTo("DELETE");
        assertThat(lastPath.get()).isEqualTo("/internal/index/42");

        server.stop(0);
        assertThatThrownBy(() -> client.deleteIndex(42L)).isInstanceOf(RestClientException.class);
    }

    @Test
    @DisplayName("상태 확인: 200이면 true, 꺼져 있으면 예외 없이 false")
    void health() {
        respond(200, "{\"status\":\"ok\"}");
        assertThat(client.isHealthy()).isTrue();
        assertThat(lastPath.get()).isEqualTo("/health");

        server.stop(0);
        assertThat(client.isHealthy()).isFalse();
    }

    @Test
    @DisplayName(".env에 AI_SERVICE_URL= 처럼 빈 값만 있으면 기본 주소(localhost:8000)를 쓴다")
    void blankBaseUrl() throws Exception {
        AiClient blank = new AiClient("  ", TOKEN, Duration.ofMillis(800), Duration.ofMillis(800), Duration.ofMillis(800));
        java.lang.reflect.Field f = AiClient.class.getDeclaredField("baseUrl");
        f.setAccessible(true);
        assertThat(f.get(blank)).isEqualTo("http://localhost:8000");
    }
}
