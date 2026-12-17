package com.lgcns.miniproject1.chat.dto;

/** 튜터 답의 출처 칩 하나: 제목 · MM/DD, 누르면 /tils/{postId} */
public record SourceResponse(Long postId, String title, String studyDate) {
}
