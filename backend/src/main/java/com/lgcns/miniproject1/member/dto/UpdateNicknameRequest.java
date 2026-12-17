package com.lgcns.miniproject1.member.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

/** 마이페이지 닉네임 수정 요청. 가입과 같은 규칙(앞뒤 공백 빼고 2~20자, 줄바꿈·제어 문자 불가) */
public record UpdateNicknameRequest(
        @NotBlank(message = MemberRules.NICKNAME_REQUIRED)
        @Size(min = MemberRules.NICKNAME_MIN, max = MemberRules.NICKNAME_MAX, message = MemberRules.NICKNAME_SIZE_MESSAGE)
        @Pattern(regexp = MemberRules.NO_CONTROL_REGEX, message = MemberRules.NICKNAME_CONTROL_MESSAGE)
        String nickname
) {
    public UpdateNicknameRequest {
        nickname = (nickname == null) ? null : nickname.strip();
    }
}
