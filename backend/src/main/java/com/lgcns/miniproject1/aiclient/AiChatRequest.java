package com.lgcns.miniproject1.aiclient;

/** POST /internal/chat 요청. memberId는 화면이 보낸 값이 아니라 JWT에서 꺼낸 값이다 */
public record AiChatRequest(Long memberId, String question) {
}
