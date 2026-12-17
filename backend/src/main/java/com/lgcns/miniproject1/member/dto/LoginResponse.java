package com.lgcns.miniproject1.member.dto;

/**
 * 로그인 성공 응답.
 * 화면은 accessToken을 저장해 두었다가 요청마다 Authorization: Bearer {accessToken} 헤더로 보낸다.
 */
public record LoginResponse(String accessToken, String tokenType, long expiresIn, String nickname) {

    public static LoginResponse bearer(String accessToken, long expiresIn, String nickname) {
        return new LoginResponse(accessToken, "Bearer", expiresIn, nickname);
    }
}
