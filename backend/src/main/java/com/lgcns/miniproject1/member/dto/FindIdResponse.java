package com.lgcns.miniproject1.member.dto;

import com.lgcns.miniproject1.member.Member;

/**
 * 아이디 찾기 결과. 화면 예시처럼 일부를 *로 가려서 돌려준다.
 * 예) 아이디 student23 → st*****23, 이메일 student@example.com → s***@example.com
 * 이메일만 알면 누구나 부를 수 있는 API라서 전체 아이디는 알려 주지 않는다.
 */
public record FindIdResponse(String maskedUsername, String maskedEmail) {

    public static FindIdResponse from(Member member) {
        return new FindIdResponse(maskUsername(member.getUsername()), maskEmail(member.getEmail()));
    }

    /** 5자 이상: 앞 2자·뒤 2자만 보이기. 3~4자: 앞 1자·뒤 1자만 보이기. 1~2자: 앞 1자만 보이기 */
    static String maskUsername(String username) {
        if (username.length() <= 2) {
            return username.charAt(0) + "*".repeat(username.length() - 1);
        }
        int keep = username.length() >= 5 ? 2 : 1;
        return username.substring(0, keep)
                + "*".repeat(username.length() - keep * 2)
                + username.substring(username.length() - keep);
    }

    /** @ 앞은 첫 글자만 보이고 나머지는 ***, 도메인은 그대로 */
    public static String maskEmail(String email) {
        int at = email.indexOf('@');
        return email.charAt(0) + "***" + email.substring(at);
    }
}
