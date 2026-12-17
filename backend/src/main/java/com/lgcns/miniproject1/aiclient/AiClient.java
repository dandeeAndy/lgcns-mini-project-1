package com.lgcns.miniproject1.aiclient;

import com.lgcns.miniproject1.exception.BusinessException;
import com.lgcns.miniproject1.exception.ErrorCode;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.MediaType;
import org.springframework.http.client.BufferingClientHttpRequestFactory;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;

import java.time.Duration;
import java.util.List;

/**
 * Python AI 서비스(ai/)를 부르는 유일한 클래스 (CLAUDE.md 6.2).
 * - 주소: AI_SERVICE_URL (비우면 http://localhost:8000)
 * - 모든 /internal/** 요청에 X-Internal-Token: {AI_INTERNAL_TOKEN} 헤더를 붙인다
 * - 타임아웃: 질문 30초, 색인·색인 삭제 10초, 상태 확인 2초 (docs/api.md)
 *
 * 질문(chat)은 실패하면 화면용 BusinessException으로 바꿔 던진다.
 * 색인(index·deleteIndex)은 실패하면 RestClientException을 그대로 던진다. 부르는 쪽(BE2)이 로그만 남기고 넘어간다.
 * 테스트에서는 이 클래스를 @MockitoBean으로 바꿔 실제 AI 서비스를 부르지 않는다.
 */
@Slf4j
@Component
public class AiClient {

    static final String TOKEN_HEADER = "X-Internal-Token";
    private static final Duration CONNECT_TIMEOUT = Duration.ofSeconds(2);

    private final RestClient chatClient;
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
        this.chatClient = build(baseUrl, internalToken, chatTimeout);
        this.indexClient = build(baseUrl, internalToken, indexTimeout);
        this.healthClient = build(baseUrl, internalToken, healthTimeout);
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

    /** 학습 튜터 질문. 실패하면 429 AI_RATE_LIMITED, 400 INVALID_INPUT, 그 밖은 503 AI_UNAVAILABLE */
    public AiChatResponse chat(Long memberId, String question, List<AiChatRequest.HistoryMessage> history) {
        try {
            AiChatResponse response = chatClient.post()
                    .uri("/internal/chat")
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(new AiChatRequest(memberId, question, history == null ? List.of() : history))
                    .retrieve()
                    .body(AiChatResponse.class);
            if (response == null || response.answer() == null) {
                log.error("[AI] /internal/chat 응답에 answer가 없습니다");
                throw new BusinessException(ErrorCode.AI_UNAVAILABLE);
            }
            return response;
        } catch (RestClientResponseException e) {
            throw toBusinessException(e.getStatusCode(), e);
        } catch (ResourceAccessException e) {
            // 연결 실패·타임아웃
            log.error("[AI] /internal/chat 연결 실패 또는 시간 초과: {}", e.getMessage());
            throw new BusinessException(ErrorCode.AI_UNAVAILABLE);
        } catch (RestClientException e) {
            // 응답 JSON 모양이 계약과 다름 등
            log.error("[AI] /internal/chat 응답 처리 실패: {}", e.getMessage());
            throw new BusinessException(ErrorCode.AI_UNAVAILABLE);
        }
    }

    private BusinessException toBusinessException(HttpStatusCode status, RestClientResponseException e) {
        if (status.value() == HttpStatus.TOO_MANY_REQUESTS.value()) {
            log.warn("[AI] OpenAI 호출 한도 (429)");
            return new BusinessException(ErrorCode.AI_RATE_LIMITED);
        }
        if (status.value() == HttpStatus.BAD_REQUEST.value()) {
            log.warn("[AI] 질문 검증 실패 (400): {}", e.getResponseBodyAsString());
            return new BusinessException(ErrorCode.INVALID_INPUT);
        }
        if (status.value() == HttpStatus.UNAUTHORIZED.value()) {
            log.error("[AI] 내부 토큰 불일치 (401). Spring과 AI 서비스의 AI_INTERNAL_TOKEN을 같은 값으로 맞추세요");
        } else {
            log.error("[AI] /internal/chat 오류 {}: {}", status.value(), e.getResponseBodyAsString());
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

    /** route 예: ["rag", "tool:my_recent_tils"] → 그중 Tool 이름만 */
    public static List<String> toolsOf(AiChatResponse response) {
        if (response.route() == null) {
            return List.of();
        }
        return response.route().stream()
                .filter(r -> r != null && r.startsWith("tool:"))
                .map(r -> r.substring("tool:".length()))
                .toList();
    }
}
