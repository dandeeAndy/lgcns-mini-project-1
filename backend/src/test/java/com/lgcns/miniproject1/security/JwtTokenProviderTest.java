package com.lgcns.miniproject1.security;

import com.lgcns.miniproject1.member.Role;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

/** JWT 발급·검증 단위 테스트 (Spring 없이 실행) */
class JwtTokenProviderTest {

    private static final String SECRET = "test-only-secret-key-for-junit-0123456789abcdef";

    @Test
    @DisplayName("발급한 토큰을 검증하면 회원번호·아이디·권한이 그대로 나온다")
    void createAndParse() {
        JwtTokenProvider provider = new JwtTokenProvider(SECRET, 60);
        String token = provider.createToken(7L, "lemon01", Role.ROLE_USER);

        MemberPrincipal principal = provider.parse(token).orElseThrow();

        assertThat(principal.getMemberId()).isEqualTo(7L);
        assertThat(principal.getUsername()).isEqualTo("lemon01");
        assertThat(principal.getRole()).isEqualTo(Role.ROLE_USER);
        assertThat(principal.getPassword()).isNull();
        assertThat(provider.getExpirationSeconds()).isEqualTo(3600);
    }

    @Test
    @DisplayName("다른 비밀키로 서명한 토큰은 거절한다")
    void rejectOtherKey() {
        JwtTokenProvider other = new JwtTokenProvider("another-secret-key-that-is-long-enough-123456", 60);
        String forged = other.createToken(1L, "hacker", Role.ROLE_ADMIN);

        assertThat(new JwtTokenProvider(SECRET, 60).parse(forged)).isEmpty();
    }

    @Test
    @DisplayName("만료된 토큰은 거절한다")
    void rejectExpired() {
        JwtTokenProvider expiredProvider = new JwtTokenProvider(SECRET, -1); // 1분 전에 이미 만료
        String token = expiredProvider.createToken(1L, "lemon01", Role.ROLE_USER);

        assertThat(expiredProvider.parse(token)).isEmpty();
    }

    @Test
    @DisplayName("형식이 틀린 토큰은 거절한다")
    void rejectGarbage() {
        assertThat(new JwtTokenProvider(SECRET, 60).parse("not-a-jwt")).isEmpty();
        assertThat(new JwtTokenProvider(SECRET, 60).parse("")).isEmpty();
    }

    @Test
    @DisplayName("비밀키가 비었거나 32바이트보다 짧으면 서버가 뜨지 않는다")
    void rejectWeakSecret() {
        assertThatThrownBy(() -> new JwtTokenProvider("", 60)).isInstanceOf(IllegalStateException.class);
        assertThatThrownBy(() -> new JwtTokenProvider("short", 60)).isInstanceOf(IllegalStateException.class);
    }
}
