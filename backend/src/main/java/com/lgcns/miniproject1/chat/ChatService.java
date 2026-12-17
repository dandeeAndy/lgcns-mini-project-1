package com.lgcns.miniproject1.chat;

import com.lgcns.miniproject1.aiclient.AiChatEvent;
import com.lgcns.miniproject1.aiclient.AiChatRequest;
import com.lgcns.miniproject1.aiclient.AiChatStream;
import com.lgcns.miniproject1.aiclient.AiClient;
import com.lgcns.miniproject1.chat.dto.ChatResponse;
import com.lgcns.miniproject1.chat.dto.SourceResponse;
import com.lgcns.miniproject1.exception.ErrorCode;
import jakarta.annotation.PreDestroy;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;
import tools.jackson.core.JacksonException;
import tools.jackson.databind.ObjectMapper;

import java.io.IOException;
import java.net.SocketTimeoutException;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.stream.Collectors;

/**
 * 학습 튜터 질문 중계 (SSE, docs/api.md 챗봇 절의 "Spring이 지킬 것").
 * 1. (이어 묻는 방이면) 내 방인지 확인하고 앞 대화를 불러온다. 남의 방이면 404 (AI를 부르지 않음)
 * 2. AI 서비스와 스트림을 연다. 여기까지의 실패는 공통 오류 JSON과 HTTP 상태로 돌려준다
 * 3. 별도 스레드에서 AI 이벤트를 화면으로 넘긴다: progress·delta는 그대로,
 *    done이 오면 질문·답을 대화방에 저장한 뒤 roomId를 더해 넘기고, error는 그대로 넘긴다
 * 4. 화면이 먼저 끊으면 AI 연결도 끊고 아무것도 저장하지 않는다
 * 이 클래스에는 @Transactional을 붙이지 않는다. AI를 기다리는 동안 DB 연결을 잡고 있지 않기 위해서다.
 */
@Slf4j
@Service
public class ChatService {

    /** AI 서비스의 Tool 이름 → 화면에 붙일 회색 태그 이름 (기획서 6.6) */
    private static final Map<String, String> TOOL_LABELS = Map.of(
            "my_recent_tils", "내 TIL 목록 조회",
            "my_til_count_by_category", "과목별 TIL 개수");

    private final AiClient aiClient;
    private final ChatHistoryService chatHistoryService;
    private final ObjectMapper objectMapper;
    /** AI 이벤트를 화면으로 넘기는 스레드. 답 하나가 끝나면 스레드도 돌아온다 */
    private final ExecutorService relayExecutor = Executors.newCachedThreadPool(new RelayThreadFactory());

    public ChatService(AiClient aiClient, ChatHistoryService chatHistoryService, ObjectMapper objectMapper) {
        this.aiClient = aiClient;
        this.chatHistoryService = chatHistoryService;
        this.objectMapper = objectMapper;
    }

    @PreDestroy
    void shutdown() {
        relayExecutor.shutdownNow();
    }

    public SseEmitter ask(Long memberId, String question, Long roomId) {
        List<AiChatRequest.HistoryMessage> history = (roomId == null)
                ? List.of()
                : chatHistoryService.loadHistory(memberId, roomId);
        AiChatStream stream = aiClient.openChat(memberId, question, history);

        SseEmitter emitter = new SseEmitter(0L); // 전체 시간 제한 없음 (이벤트 사이 30초는 AiClient가 지킨다)
        emitter.onCompletion(stream::close);
        emitter.onTimeout(stream::close);
        emitter.onError(e -> stream.close());
        relayExecutor.execute(() -> relay(memberId, roomId, question, stream, emitter));
        return emitter;
    }

    private void relay(Long memberId, Long roomId, String question, AiChatStream stream, SseEmitter emitter) {
        try (stream) {
            AiChatEvent event;
            while ((event = stream.next()) != null) {
                switch (event.name()) {
                    case AiChatEvent.PROGRESS, AiChatEvent.DELTA -> send(emitter, event.name(), compact(event.data()));
                    case AiChatEvent.DONE -> {
                        finish(memberId, roomId, question, event.data(), emitter);
                        return;
                    }
                    case AiChatEvent.ERROR -> {
                        sendErrorAndClose(emitter, errorCodeOf(event.data()), "AI 서비스 error 이벤트");
                        return;
                    }
                    default -> log.debug("[Chat] 모르는 이벤트 무시: {}", event.name());
                }
            }
            if (!stream.isClosed()) {
                sendErrorAndClose(emitter, ErrorCode.AI_UNAVAILABLE, "done·error 없이 스트림이 끝남");
            }
        } catch (SocketTimeoutException e) {
            sendErrorAndClose(emitter, ErrorCode.AI_UNAVAILABLE, "30초 동안 이벤트 없음");
        } catch (ClientGoneException e) {
            log.info("[Chat] 화면이 답을 받기 전에 연결을 끊음. AI 연결도 끊고 저장하지 않음 memberId={}", memberId);
        } catch (IOException e) {
            if (stream.isClosed()) {
                log.info("[Chat] 화면 연결이 끊겨 AI 연결을 닫음 memberId={}", memberId);
            } else {
                sendErrorAndClose(emitter, ErrorCode.AI_UNAVAILABLE, "AI 스트림 읽기 실패: " + e.getMessage());
            }
        } catch (RuntimeException e) {
            log.error("[Chat] 답 중계 중 예상하지 못한 오류", e);
            sendErrorAndClose(emitter, ErrorCode.AI_UNAVAILABLE, "예상하지 못한 오류");
        }
    }

    /** done: 저장 → roomId를 더한 done을 화면에 → 스트림 닫기. 저장에 실패하면 done 대신 error */
    private void finish(Long memberId, Long roomId, String question, String data, SseEmitter emitter) {
        AiDone done;
        try {
            done = objectMapper.readValue(data, AiDone.class);
        } catch (JacksonException e) {
            sendErrorAndClose(emitter, ErrorCode.AI_UNAVAILABLE, "done 이벤트 JSON을 읽지 못함");
            return;
        }
        if (done.answer() == null || done.answer().isBlank()) {
            sendErrorAndClose(emitter, ErrorCode.AI_UNAVAILABLE, "done 이벤트에 answer가 없음");
            return;
        }
        List<SourceResponse> sources = toSources(done.sources());
        String toolName = toToolName(done);

        Long savedRoomId;
        try {
            savedRoomId = chatHistoryService.saveExchange(memberId, roomId, question, done.answer(), sources, toolName);
        } catch (RuntimeException e) {
            log.error("[Chat] 대화 저장 실패", e);
            sendErrorAndClose(emitter, ErrorCode.AI_UNAVAILABLE, "대화 저장 실패");
            return;
        }
        log.info("[Chat] 답 완료 memberId={} roomId={} sources={} tool={}", memberId, savedRoomId, sources.size(), toolName);
        try {
            send(emitter, AiChatEvent.DONE, objectMapper.writeValueAsString(
                    new ChatResponse(savedRoomId, done.answer(), sources, toolName)));
            emitter.complete();
        } catch (ClientGoneException e) {
            log.info("[Chat] 저장 뒤 화면 연결이 끊김 memberId={} roomId={}", memberId, savedRoomId);
        }
    }

    private void send(SseEmitter emitter, String name, String json) {
        try {
            emitter.send(SseEmitter.event().name(name).data(json, MediaType.APPLICATION_JSON));
        } catch (IOException | IllegalStateException e) {
            throw new ClientGoneException();
        }
    }

    private void sendErrorAndClose(SseEmitter emitter, ErrorCode code, String reason) {
        log.warn("[Chat] 스트림 오류 {} - {}", code.name(), reason);
        try {
            send(emitter, AiChatEvent.ERROR, objectMapper.writeValueAsString(
                    Map.of("code", code.name(), "message", code.getMessage())));
            emitter.complete();
        } catch (ClientGoneException ignored) {
            // 화면이 이미 떠남
        }
    }

    /** AI의 error 이벤트 code → 화면용 code (AI_RATE_LIMITED 아니면 모두 AI_UNAVAILABLE) */
    private ErrorCode errorCodeOf(String data) {
        try {
            String code = objectMapper.readTree(data).path("code").asString("");
            return ErrorCode.AI_RATE_LIMITED.name().equals(code) ? ErrorCode.AI_RATE_LIMITED : ErrorCode.AI_UNAVAILABLE;
        } catch (JacksonException e) {
            return ErrorCode.AI_UNAVAILABLE;
        }
    }

    /** 한 줄 JSON으로 다시 써서 넘긴다 (SSE data는 한 줄이어야 한다). JSON이 아니면 그대로 */
    private String compact(String data) {
        try {
            return objectMapper.writeValueAsString(objectMapper.readTree(data));
        } catch (JacksonException e) {
            return data.replace('\n', ' ');
        }
    }

    /** 같은 글은 한 번만 (AI 서비스도 지키지만 한 번 더) */
    private static List<SourceResponse> toSources(List<AiDone.Source> sources) {
        if (sources == null) {
            return List.of();
        }
        return sources.stream()
                .filter(Objects::nonNull)
                .map(s -> new SourceResponse(s.postId(), s.title(), s.studyDate()))
                .collect(Collectors.toCollection(LinkedHashSet::new))
                .stream().toList();
    }

    /**
     * 화면 태그용 Tool 이름. 지금 AI 계약의 done에는 도구 정보가 없어 null이다.
     * AI 서비스가 done에 route(예: ["rag","tool:my_recent_tils"])를 넣어 주면 태그 이름으로 바꿔 쓴다.
     */
    private static String toToolName(AiDone done) {
        if (done.route() == null) {
            return null;
        }
        List<String> labels = done.route().stream()
                .filter(r -> r != null && r.startsWith("tool:"))
                .map(r -> r.substring("tool:".length()))
                .map(t -> TOOL_LABELS.getOrDefault(t, t))
                .distinct()
                .toList();
        if (labels.isEmpty()) {
            return null;
        }
        String joined = String.join(", ", labels);
        return joined.length() > 50 ? joined.substring(0, 50) : joined; // tool_name 칸은 50자
    }

    /** AI done 이벤트의 data */
    record AiDone(String answer, List<Source> sources, List<String> route) {
        record Source(Long postId, String title, String studyDate) {
        }
    }

    /** 화면 연결이 끊겨 보낼 수 없음 */
    private static class ClientGoneException extends RuntimeException {
    }

    private static class RelayThreadFactory implements java.util.concurrent.ThreadFactory {
        private final AtomicInteger seq = new AtomicInteger();

        @Override
        public Thread newThread(Runnable r) {
            Thread t = new Thread(r, "chat-relay-" + seq.incrementAndGet());
            t.setDaemon(true);
            return t;
        }
    }
}
