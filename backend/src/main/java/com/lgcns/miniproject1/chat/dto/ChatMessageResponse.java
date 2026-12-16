package com.lgcns.miniproject1.chat.dto;

import com.lgcns.miniproject1.chat.ChatRole;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 지난 대화의 말풍선 하나.
 *
 * @param role     USER(내 질문, 오른쪽) / ASSISTANT(튜터 답, 왼쪽)
 * @param sources  튜터 답의 출처. 질문이면 빈 배열
 * @param toolName 튜터 답에 쓴 Tool 표시 이름, 없으면 null
 */
public record ChatMessageResponse(Long id, ChatRole role, String content, List<SourceResponse> sources,
                                  String toolName, LocalDateTime createdAt) {
}
