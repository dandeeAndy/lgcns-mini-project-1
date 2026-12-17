package com.lgcns.miniproject1.member.dto;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

import java.util.Locale;

/** 이메일 중복 확인 요청. 가입과 같은 규칙으로 다듬고 검사한다 */
public record CheckEmailRequest(
        @NotBlank(message = MemberRules.EMAIL_REQUIRED)
        @Email(regexp = MemberRules.EMAIL_REGEX, message = MemberRules.EMAIL_MESSAGE)
        @Size(max = MemberRules.EMAIL_MAX, message = MemberRules.EMAIL_SIZE_MESSAGE)
        String email
) {
    public CheckEmailRequest {
        email = (email == null) ? null : email.strip().toLowerCase(Locale.ROOT);
    }
}
