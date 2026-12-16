package com.lgcns.miniproject1.member.dto;

import com.lgcns.miniproject1.member.Member;

/** 회원가입 성공 응답. 비밀번호·이메일은 돌려주지 않는다 */
public record SignupResponse(Long id, String username, String nickname) {

    public static SignupResponse from(Member member) {
        return new SignupResponse(member.getId(), member.getUsername(), member.getNickname());
    }
}
