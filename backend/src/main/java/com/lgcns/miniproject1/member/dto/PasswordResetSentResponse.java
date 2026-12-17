package com.lgcns.miniproject1.member.dto;

/** 보안키 메일을 보낸 결과. 화면 안내용으로 가린 이메일과 유효 시간(분)을 돌려준다 */
public record PasswordResetSentResponse(String maskedEmail, long expiresInMinutes) {
}
