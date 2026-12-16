package com.lgcns.miniproject1.member.dto;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

import java.util.Locale;

/** 아이디 찾기 요청. 가입할 때처럼 앞뒤 공백을 빼고 소문자로 맞춘다 */
public record FindIdRequest(
        @NotBlank(message = "이메일을 입력하세요.")
        @Email(regexp = "^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", message = "이메일 형식이 아닙니다.")
        @Size(max = 100, message = "이메일은 100자 이하로 입력하세요.")
        String email
) {
    public FindIdRequest {
        email = (email == null) ? null : email.strip().toLowerCase(Locale.ROOT);
    }
}
