package com.lgcns.miniproject1.member.dto;

import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

/** 비밀번호 재설정: 메일로 받은 보안키 + 새 비밀번호. 새 비밀번호 규칙은 가입과 같다 */
public record PasswordResetConfirmRequest(
        @NotBlank(message = "보안키를 입력하세요.")
        @Size(max = 50, message = "보안키가 맞지 않아요.")
        String resetKey,

        @NotBlank(message = MemberRules.PASSWORD_REQUIRED)
        @Size(min = MemberRules.PASSWORD_MIN, max = MemberRules.PASSWORD_MAX, message = MemberRules.PASSWORD_SIZE_MESSAGE)
        @Pattern(regexp = MemberRules.PASSWORD_CHARS_REGEX, message = MemberRules.PASSWORD_CHARS_MESSAGE)
        @Pattern(regexp = MemberRules.PASSWORD_MIX_REGEX, message = MemberRules.PASSWORD_MIX_MESSAGE)
        String newPassword,

        String newPasswordConfirm // 선택: 보내면 서버도 같은지 확인한다
) {
    /** 보안키는 복사·붙여넣기 실수를 줄이려고 앞뒤 공백을 빼고 대문자로 맞춘다 */
    public PasswordResetConfirmRequest {
        resetKey = (resetKey == null) ? null : resetKey.strip().toUpperCase(java.util.Locale.ROOT);
    }

    @AssertTrue(message = "비밀번호가 일치하지 않습니다.")
    public boolean isNewPasswordConfirm() {
        return newPassword == null || newPasswordConfirm == null || newPassword.equals(newPasswordConfirm);
    }
}
