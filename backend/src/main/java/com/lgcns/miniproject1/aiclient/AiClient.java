package com.lgcns.miniproject1.aiclient;

import com.lgcns.miniproject1.exception.BusinessException;
import com.lgcns.miniproject1.exception.ErrorCode;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.client.BufferingClientHttpRequestFactory;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.json.JsonMapper;

import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.List;

/**
 * Python AI 서비스(ai/)를 부르는 유일한 클래스 (CLAUDE.md 6.2).
 * - 주소: AI_SERVICE_URL (비우면 http://localhost:8000)
 * - 모든 /internal/** 요청에 X-Internal-Token: {AI_INTERNAL_TOKEN} 헤더를 붙인다
 * - 타임아웃: 질문은 이벤트 사이 30초(전체 시간 제한 없음, SSE), 색인·색인 삭제 10초, 상태 확인 2초 (docs/api.md)
 *
 * 질문(openChat)은 스트림을 열기 전에 실패하면 화면용 BusinessException으로 바꿔 던진다.
 * 색인(index·deleteIndex)은 실패하면 RestClientException을 그대로 던진다. 부르는 쪽(BE2)이 로그만 남기고 넘어간다.
 * 테스트에서는 이 클래스를 @MockitoBean으로 바꿔 실제 AI 서비스를 부르지 않는다.
 */
@Slf4j
@Component
public class AiClient {

    static final String TOKEN_HEADER = "X-Internal-Token";
    static final String DEFAULT_BASE_URL = "http://localhost:8000";
    private static final Duration CONNECT_TIMEOUT = Duration.ofSeconds(2);

    private final String baseUrl;
    private final String internalToken;
    private final Duration chatIdleTimeout;
    private final ObjectMapper objectMapper = JsonMapper.builder().build();
    private final RestClient indexClient;
    private final RestClient healthClient;

    @Autowired
    public AiClient(@Value("${ai.service-url}") String baseUrl,
                    @Value("${ai.internal-token}") String internalToken) {
        this(baseUrl, internalToken, Duration.ofSeconds(30), Duration.ofSeconds(10), Duration.ofSeconds(2));
    }

    /** 테스트에서 타임아웃을 짧게 바꿔 쓰기 위한 생성자 */
    AiClient(String baseUrl, String internalToken, Duration chatTimeout, Duration indexTimeout, Duration healthTimeout) {
        if (internalToken == null || internalToken.isBlank()) {
            // 서버는 켜지되, 질문하면 AI 서비스가 401을 돌려줘 503으로 안내된다
            log.warn("AI_INTERNAL_TOKEN이 비어 있습니다. 루트 .env에 AI 서비스와 같은 값을 넣어 주세요.");
        }
        // .env에 AI_SERVICE_URL= 처럼 빈 값만 있으면 기본 주소를 쓴다
        String url = (baseUrl == null || baseUrl.isBlank()) ? DEFAULT_BASE_URL : baseUrl.strip();
        this.baseUrl = url.endsWith("/") ? url.substring(0, url.length() - 1) : url;
        this.internalToken = internalToken == null ? "" : internalToken;
        this.chatIdleTimeout = chatTimeout;
        this.indexClient = build(this.baseUrl, internalToken, indexTimeout);
        this.healthClient = build(this.baseUrl, internalToken, healthTimeout);
    }

    private static RestClient build(String baseUrl, String token, Duration readTimeout) {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(CONNECT_TIMEOUT);
        factory.setReadTimeout(readTimeout);
        return RestClient.builder()
                .baseUrl(baseUrl)
                // 본문을 다 모아서 Content-Length와 함께 보낸다(나눠 보내기 chunked 대신). 받는 서버가 본문 길이를 바로 안다
                .requestFactory(new BufferingClientHttpRequestFactory(factory))
                .defaultHeader(TOKEN_HEADER, token == null ? "" : token)
                .build();
    }

    /**
     * 학습 튜터 질문. AI 서비스와 SSE 연결을 열고, 200이면 이벤트를 읽을 스트림을 돌려준다.
     * 스트림을 열기 전의 실패는 예외로 던진다: 429 AI_RATE_LIMITED, 400 INVALID_INPUT, 그 밖(연결 실패·401·5xx 등)은 503 AI_UNAVAILABLE.
     * 스트림을 연 뒤의 실패(error 이벤트, 30초 무응답, done 없이 끝남)는 부르는 쪽(ChatService)이 처리한다.
     * 다 쓴 스트림은 반드시 close()한다.
     */
    public AiChatStream openChat(Long memberId, String question, List<AiChatRequest.HistoryMessage> history) {
        byte[] body = objectMapper.writeValueAsBytes(
                new AiChatRequest(memberId, question, history == null ? List.of() : history));
        HttpURLConnection conn = null;
        try {
            conn = (HttpURLConnection) URI.create(baseUrl + "/internal/chat").toURL().openConnection();
            conn.setRequestMethod("POST");
            conn.setConnectTimeout((int) CONNECT_TIMEOUT.toMillis());
            conn.setReadTimeout((int) chatIdleTimeout.toMillis()); // 이벤트(ping 포함) 사이 최대 대기
            conn.setDoOutput(true);
            conn.setFixedLengthStreamingMode(body.length); // Content-Length와 함께 보낸다
            conn.setRequestProperty("Content-Type", "application/json");
            conn.setRequestProperty("Accept", "text/event-stream");
            conn.setRequestProperty(TOKEN_HEADER, internalToken);
            try (OutputStream out = conn.getOutputStream()) {
                out.write(body);
            }

            int status = conn.getResponseCode();
            if (status != 200) {
                String error = readError(conn);
                conn.disconnect();
                throw toBusinessException(status, error);
            }
            HttpURLConnection opened = conn;
            return new AiChatStream(
                    new InputStreamReader(conn.getInputStream(), StandardCharsets.UTF_8), opened::disconnect);
        } catch (IOException e) {
            // 연결 실패·응답 헤더를 30초 안에 못 받음
            log.error("[AI] /internal/chat 연결 실패 또는 시간 초과: {}", e.getMessage());
            if (conn != null) {
                conn.disconnect();
            }
            throw new BusinessException(ErrorCode.AI_UNAVAILABLE);
        }
    }

    private static String readError(HttpURLConnection conn) {
        try (InputStream err = conn.getErrorStream()) {
            return err == null ? "" : new String(err.readAllBytes(), StandardCharsets.UTF_8);
        } catch (IOException e) {
            return "";
        }
    }

    private BusinessException toBusinessException(int status, String body) {
        if (status == HttpStatus.TOO_MANY_REQUESTS.value()) {
            log.warn("[AI] OpenAI 호출 한도 (429)");
            return new BusinessException(ErrorCode.AI_RATE_LIMITED);
        }
        if (status == HttpStatus.BAD_REQUEST.value()) {
            log.warn("[AI] 질문 검증 실패 (400): {}", body);
            return new BusinessException(ErrorCode.INVALID_INPUT);
        }
        if (status == HttpStatus.UNAUTHORIZED.value()) {
            log.error("[AI] 내부 토큰 불일치 (401). Spring과 AI 서비스의 AI_INTERNAL_TOKEN을 같은 값으로 맞추세요");
        } else {
            log.error("[AI] /internal/chat 오류 {}: {}", status, body);
        }
        return new BusinessException(ErrorCode.AI_UNAVAILABLE);
    }

    /** TIL 색인 (같은 postId면 AI 서비스가 다시 색인). 실패하면 RestClientException */
    public void index(AiIndexRequest request) {
        indexClient.post()
                .uri("/internal/index")
                .contentType(MediaType.APPLICATION_JSON)
                .body(request)
                .retrieve()
                .toBodilessEntity();
    }

    /** TIL 색인 삭제 (없는 글도 204). 실패하면 RestClientException */
    public void deleteIndex(Long postId) {
        indexClient.delete()
                .uri("/internal/index/{postId}", postId)
                .retrieve()
                .toBodilessEntity();
    }

    /** AI 서비스가 켜져 있는지. 예외를 던지지 않는다 */
    public boolean isHealthy() {
        try {
            healthClient.get().uri("/health").retrieve().toBodilessEntity();
            return true;
        } catch (RestClientException e) {
            return false;
        }
    }
}
