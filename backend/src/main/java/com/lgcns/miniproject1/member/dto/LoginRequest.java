package com.lgcns.miniproject1.member.dto;

import jakarta.validation.constraints.NotBlank;

import java.util.Locale;

public record LoginRequest(
        @NotBlank(message = "아이디를 입력하세요.")
        String username,

        @NotBlank(message = "비밀번호를 입력하세요.")
        String password
) {
    /** 가입 때처럼 아이디는 앞뒤 공백을 빼고 소문자로 맞춘다. 비밀번호는 그대로 */
    public LoginRequest {
        username = (username == null) ? null : username.strip().toLowerCase(Locale.ROOT);
    }
}
