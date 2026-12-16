package com.lgcns.miniproject1.aiclient;

import java.util.List;

/**
 * POST /internal/chat 응답.
 *
 * @param sources 답의 근거가 된 글. Tool로만 답했으면 빈 배열
 * @param route   이 질문에 쓰인 경로 (예: ["rag"], ["tool:my_recent_tils"]). 로그와 Tool 표시에만 쓴다
 */
public record AiChatResponse(String answer, List<Source> sources, List<String> route) {

    /** 출처 한 건. studyDate는 YYYY-MM-DD */
    public record Source(Long postId, String title, String studyDate) {
    }
}
