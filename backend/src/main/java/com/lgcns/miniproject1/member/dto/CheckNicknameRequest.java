package com.lgcns.miniproject1.member.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

/** 닉네임 중복 확인 요청. 가입과 같은 규칙으로 다듬고 검사한다 */
public record CheckNicknameRequest(
        @NotBlank(message = MemberRules.NICKNAME_REQUIRED)
        @Size(min = MemberRules.NICKNAME_MIN, max = MemberRules.NICKNAME_MAX, message = MemberRules.NICKNAME_SIZE_MESSAGE)
        @Pattern(regexp = MemberRules.NO_CONTROL_REGEX, message = MemberRules.NICKNAME_CONTROL_MESSAGE)
        String nickname
) {
    public CheckNicknameRequest {
        nickname = (nickname == null) ? null : nickname.strip();
    }
}
