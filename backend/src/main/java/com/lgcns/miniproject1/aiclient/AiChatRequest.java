package com.lgcns.miniproject1.aiclient;

import java.util.List;

/**
 * POST /internal/chat 요청. memberId는 화면이 보낸 값이 아니라 JWT에서 꺼낸 값이다.
 *
 * @param history 같은 채팅방의 지난 질문·답(오래된 것부터). 새 채팅이면 빈 배열.
 *                AI 서비스가 앞 대화를 기억해서 답하는 데 쓴다
 */
public record AiChatRequest(Long memberId, String question, List<HistoryMessage> history) {

    /** role: "user"(질문) 또는 "assistant"(튜터 답) */
    public record HistoryMessage(String role, String content) {
    }
}
