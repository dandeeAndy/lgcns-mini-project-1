package com.lgcns.miniproject1.aiclient;

import java.io.BufferedReader;
import java.io.Closeable;
import java.io.IOException;
import java.io.Reader;
import java.io.StringReader;

/**
 * AI 서비스의 SSE 응답을 이벤트 단위로 읽는다 (SSE 규격: 빈 줄로 이벤트를 나누고, ':'로 시작하는 줄은 무시).
 * next()는 이벤트가 올 때까지 기다리고, 스트림이 끝나면 null을 돌려준다.
 * 이벤트 사이에 30초 동안 아무것도 오지 않으면 java.net.SocketTimeoutException(IOException)이 난다.
 * close()하면 AI 서비스와의 연결을 끊는다. AI 서비스는 연결이 끊기면 OpenAI 호출을 멈춘다.
 */
public class AiChatStream implements Closeable {

    private final BufferedReader reader;
    private final Runnable onClose;
    private volatile boolean closed;

    public AiChatStream(Reader reader, Runnable onClose) {
        this.reader = reader instanceof BufferedReader br ? br : new BufferedReader(reader);
        this.onClose = onClose;
    }

    /** 테스트용: SSE 글을 그대로 읽는 스트림 */
    public static AiChatStream fromText(String sse) {
        return new AiChatStream(new StringReader(sse), () -> { });
    }

    public AiChatEvent next() throws IOException {
        String name = null;
        StringBuilder data = null;
        String line;
        while ((line = reader.readLine()) != null) {
            if (line.isEmpty()) {
                if (data != null) {
                    return new AiChatEvent(name == null ? "message" : name, data.toString());
                }
                name = null; // data 없는 이벤트는 버린다
                continue;
            }
            if (line.startsWith(":")) {
                continue; // ": ping" 같은 주석 줄
            }
            int colon = line.indexOf(':');
            String field = colon < 0 ? line : line.substring(0, colon);
            String value = colon < 0 ? "" : line.substring(colon + 1);
            if (value.startsWith(" ")) {
                value = value.substring(1);
            }
            if (field.equals("event")) {
                name = value;
            } else if (field.equals("data")) {
                data = (data == null) ? new StringBuilder(value) : data.append('\n').append(value);
            }
        }
        return null; // 스트림 끝
    }

    public boolean isClosed() {
        return closed;
    }

    @Override
    public void close() {
        if (closed) {
            return;
        }
        closed = true;
        onClose.run();
        try {
            reader.close();
        } catch (IOException ignored) {
            // 이미 끊긴 연결
        }
    }
}
