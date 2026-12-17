package com.lgcns.miniproject1.aiclient;

/**
 * AI 서비스가 SSE로 보낸 이벤트 하나.
 *
 * @param name progress · delta · done · error (모르는 이름도 그대로 담는다)
 * @param data 한 줄짜리 JSON 문자열
 */
public record AiChatEvent(String name, String data) {

    public static final String PROGRESS = "progress";
    public static final String DELTA = "delta";
    public static final String DONE = "done";
    public static final String ERROR = "error";
}
