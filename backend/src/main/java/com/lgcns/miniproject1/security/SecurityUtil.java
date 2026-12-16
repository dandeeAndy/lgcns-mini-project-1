package com.lgcns.miniproject1.security;

import com.lgcns.miniproject1.exception.BusinessException;
import com.lgcns.miniproject1.exception.ErrorCode;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;

/**
 * 지금 요청을 보낸 회원의 번호를 꺼내는 도우미.
 * 회원번호는 브라우저가 보내는 값(파라미터·본문)을 믿지 않고, 검증된 JWT에서만 꺼낸다.
 * 글 주인 확인(작성자 == 로그인 회원)도 이 값으로 한다.
 */
public final class SecurityUtil {

    private SecurityUtil() {
    }

    public static Long currentMemberId() {
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        if (authentication == null || !(authentication.getPrincipal() instanceof MemberPrincipal principal)) {
            throw new BusinessException(ErrorCode.UNAUTHORIZED);
        }
        return principal.getMemberId();
    }
}
