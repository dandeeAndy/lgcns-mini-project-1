package com.lgcns.miniproject1.member.dto;

import jakarta.validation.constraints.NotBlank;

/** 회원 탈퇴 요청. 실수나 남이 누르는 것을 막으려고 지금 비밀번호를 한 번 더 받는다 */
public record WithdrawRequest(
        @NotBlank(message = "비밀번호를 입력해 주세요.")
        String password
) {
}
