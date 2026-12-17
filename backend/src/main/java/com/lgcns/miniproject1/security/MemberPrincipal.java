package com.lgcns.miniproject1.security;

import com.lgcns.miniproject1.member.Member;
import com.lgcns.miniproject1.member.Role;
import lombok.Getter;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.userdetails.UserDetails;

import java.util.Collection;
import java.util.List;

/**
 * Spring Security가 "로그인한 사람"으로 다루는 객체(UserDetails 구현).
 * - 로그인할 때: DB의 회원으로 만든다(비밀번호 해시 포함) → DaoAuthenticationProvider가 BCrypt로 비교
 * - 로그인 뒤 요청: JWT 안의 정보로 만든다(비밀번호 없음, DB 조회 없음)
 */
@Getter
public class MemberPrincipal implements UserDetails {

    private final Long memberId;
    private final String username;
    private final String password;
    private final Role role;

    private MemberPrincipal(Long memberId, String username, String password, Role role) {
        this.memberId = memberId;
        this.username = username;
        this.password = password;
        this.role = role;
    }

    public static MemberPrincipal from(Member member) {
        return new MemberPrincipal(member.getId(), member.getUsername(), member.getPassword(), member.getRole());
    }

    public static MemberPrincipal fromToken(Long memberId, String username, Role role) {
        return new MemberPrincipal(memberId, username, null, role);
    }

    @Override
    public Collection<? extends GrantedAuthority> getAuthorities() {
        return List.of(new SimpleGrantedAuthority(role.name())); // ROLE_USER → hasRole('USER')
    }
}
