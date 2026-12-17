package com.lgcns.miniproject1.chat;

import com.lgcns.miniproject1.aiclient.AiChatRequest;
import com.lgcns.miniproject1.aiclient.AiChatResponse;
import com.lgcns.miniproject1.aiclient.AiClient;
import com.lgcns.miniproject1.chat.dto.ChatResponse;
import com.lgcns.miniproject1.chat.dto.SourceResponse;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/**
 * 학습 튜터 질문 중계: (이어 묻는 대화방 확인·앞 대화 불러오기) → 질문 + 앞 대화 → AI 서비스 → 답·출처를 대화방에 저장 → 화면에 응답.
 * AI 서비스가 실패하면 AiClient가 429/503 예외를 던지고, 이때는 아무것도 저장하지 않는다(화면이 다시 보내기).
 * 이 클래스에는 @Transactional을 붙이지 않는다. AI를 기다리는 30초 동안 DB 연결을 잡고 있지 않기 위해서다.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class ChatService {

    /** AI 서비스의 Tool 이름 → 화면에 붙일 회색 태그 이름 (기획서 6.6) */
    private static final Map<String, String> TOOL_LABELS = Map.of(
            "my_recent_tils", "내 TIL 목록 조회",
            "my_til_count_by_category", "과목별 TIL 개수");

    private final AiClient aiClient;
    private final ChatHistoryService chatHistoryService;

    public ChatResponse ask(Long memberId, String question, Long roomId) {
        // 이어서 묻는 방이면 앞 대화를 함께 보내 AI가 기억하고 답하게 한다. 남의 방이면 AI를 부르지 않고 404
        List<AiChatRequest.HistoryMessage> history = (roomId == null)
                ? List.of()
                : chatHistoryService.loadHistory(memberId, roomId);
        AiChatResponse ai = aiClient.chat(memberId, question, history);
        log.info("[Chat] memberId={} route={}", memberId, ai.route()); // 질문 내용은 남기지 않는다

        List<SourceResponse> sources = toSources(ai.sources());
        String toolName = toToolName(AiClient.toolsOf(ai));
        Long savedRoomId = chatHistoryService.saveExchange(memberId, roomId, question, ai.answer(), sources, toolName);
        return new ChatResponse(savedRoomId, ai.answer(), sources, toolName);
    }

    /** 같은 글은 한 번만 (AI 서비스도 지키지만 한 번 더) */
    private static List<SourceResponse> toSources(List<AiChatResponse.Source> sources) {
        if (sources == null) {
            return List.of();
        }
        return sources.stream()
                .filter(Objects::nonNull)
                .map(s -> new SourceResponse(s.postId(), s.title(), s.studyDate()))
                .collect(java.util.stream.Collectors.toCollection(LinkedHashSet::new))
                .stream().toList();
    }

    private static String toToolName(List<String> tools) {
        if (tools.isEmpty()) {
            return null;
        }
        String joined = String.join(", ", tools.stream()
                .map(t -> TOOL_LABELS.getOrDefault(t, t))
                .distinct()
                .toList());
        return joined.length() > 50 ? joined.substring(0, 50) : joined; // tool_name 칸은 50자
    }
}
