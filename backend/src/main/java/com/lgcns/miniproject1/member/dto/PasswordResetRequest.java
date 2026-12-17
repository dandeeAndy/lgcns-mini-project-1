package com.lgcns.miniproject1.member.dto;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

import java.util.Locale;

/** 비밀번호 찾기: 가입 이메일로 보안키 받기 */
public record PasswordResetRequest(
        @NotBlank(message = MemberRules.EMAIL_REQUIRED)
        @Email(regexp = MemberRules.EMAIL_REGEX, message = MemberRules.EMAIL_MESSAGE)
        @Size(max = MemberRules.EMAIL_MAX, message = MemberRules.EMAIL_SIZE_MESSAGE)
        String email
) {
    public PasswordResetRequest {
        email = (email == null) ? null : email.strip().toLowerCase(Locale.ROOT);
    }
}
