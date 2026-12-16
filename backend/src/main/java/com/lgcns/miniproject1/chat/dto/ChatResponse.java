package com.lgcns.miniproject1.chat.dto;

import java.util.List;

/**
 * POST /api/chat 응답.
 *
 * @param sources  출처 칩. Tool로만 답했으면 빈 배열
 * @param toolName 답에 Tool을 썼으면 화면에 붙일 이름(예: "내 TIL 목록 조회"), 안 썼으면 null
 */
public record ChatResponse(String answer, List<SourceResponse> sources, String toolName) {
}
