package com.lgcns.miniproject1.member.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;

import java.util.Locale;

/** 아이디 중복 확인 요청. 가입과 같은 규칙으로 다듬고 검사한다 */
public record CheckUsernameRequest(
        @NotBlank(message = MemberRules.USERNAME_REQUIRED)
        @Pattern(regexp = MemberRules.USERNAME_REGEX, message = MemberRules.USERNAME_MESSAGE)
        String username
) {
    public CheckUsernameRequest {
        username = (username == null) ? null : username.strip().toLowerCase(Locale.ROOT);
    }
}
