package com.lgcns.miniproject1.member;

/**
 * 회원 권한. Spring Security에서 hasAuthority('ROLE_ADMIN') 처럼 그대로 쓸 수 있게 ROLE_ 접두사를 붙인다.
 */
public enum Role {
    ROLE_USER,
    ROLE_ADMIN
}
