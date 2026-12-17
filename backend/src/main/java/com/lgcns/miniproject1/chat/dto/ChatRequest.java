package com.lgcns.miniproject1.chat.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/**
 * 학습 튜터 질문. 공백만 있거나 500자를 넘으면 AI 서비스를 부르기 전에 400으로 막는다.
 * roomId: 이어서 물을 대화방 번호. 비우면(새 채팅) 질문이 성공할 때 대화방을 새로 만든다.
 */
public record ChatRequest(
        @NotBlank(message = "질문을 1~500자로 입력해 주세요.")
        @Size(max = 500, message = "질문을 1~500자로 입력해 주세요.")
        String question,

        Long roomId
) {
    public ChatRequest {
        question = (question == null) ? null : question.strip();
    }
}
