package com.lgcns.miniproject1.chat.dto;

import java.util.List;

/**
 * POST /api/chat 응답.
 *
 * @param roomId   이 질문이 들어간 대화방 번호(새 채팅이었으면 새로 만든 번호). 다음 질문에 그대로 보낸다
 * @param sources  출처 칩. Tool로만 답했으면 빈 배열
 * @param toolName Tool 표시 이름 자리. 지금은 쓰지 않아 늘 null (이슈 #24)
 */
public record ChatResponse(Long roomId, String answer, List<SourceResponse> sources, String toolName) {
}
