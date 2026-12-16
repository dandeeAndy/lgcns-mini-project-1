package com.lgcns.miniproject1.member.dto;

import com.lgcns.miniproject1.member.Member;

/** 내 정보 응답 (홈 헤더의 닉네임 표시, 로그인 상태 확인용) */
public record MemberResponse(Long id, String username, String email, String nickname) {

    public static MemberResponse from(Member member) {
        return new MemberResponse(member.getId(), member.getUsername(), member.getEmail(), member.getNickname());
    }
}
