package com.lgcns.miniproject1.aiclient;

/**
 * POST /internal/index 요청 (docs/api.md 내부 API 절).
 * BE2가 TIL 저장·수정 커밋 뒤에 만들어서 AiClient.index()로 보낸다.
 *
 * @param category  과목 이름 (예: "DB")
 * @param studyDate YYYY-MM-DD
 * @param content   마크다운 본문 (1~20,000자)
 */
public record AiIndexRequest(Long postId, Long memberId, String title, String category,
                             String studyDate, String content) {
}
