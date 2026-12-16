package com.lgcns.miniproject1.security;

import com.lgcns.miniproject1.member.Role;
import io.jsonwebtoken.Claims;
import io.jsonwebtoken.JwtException;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Date;
import java.util.Optional;

/**
 * JWT(로그인 증표)를 만들고 검사한다.
 * 비밀키는 코드나 properties 파일에 쓰지 않고 환경변수 JWT_SECRET으로만 받는다.
 * 토큰 안에는 회원번호(sub), 아이디, 권한만 넣는다. 비밀번호·이메일 같은 개인정보는 넣지 않는다.
 */
@Slf4j
@Component
public class JwtTokenProvider {

    private static final int MIN_SECRET_BYTES = 32; // HS256은 256비트(32바이트) 이상 키가 필요

    private final SecretKey key;
    private final Duration expiration;

    public JwtTokenProvider(@Value("${jwt.secret}") String secret,
                            @Value("${jwt.expiration-minutes}") long expirationMinutes) {
        if (secret == null || secret.getBytes(StandardCharsets.UTF_8).length < MIN_SECRET_BYTES) {
            throw new IllegalStateException(
                    "JWT_SECRET 환경변수가 비어 있거나 32자보다 짧습니다. 루트 .env.example을 참고해 설정하세요.");
        }
        this.key = Keys.hmacShaKeyFor(secret.getBytes(StandardCharsets.UTF_8));
        this.expiration = Duration.ofMinutes(expirationMinutes);
    }

    /** 로그인 성공 시 발급 */
    public String createToken(Long memberId, String username, Role role) {
        Date now = new Date();
        return Jwts.builder()
                .subject(String.valueOf(memberId))
                .claim("username", username)
                .claim("role", role.name())
                .issuedAt(now)
                .expiration(new Date(now.getTime() + expiration.toMillis()))
                .signWith(key) // HS256 서명: 비밀키가 없으면 위조할 수 없다
                .compact();
    }

    /** 서명과 만료를 확인하고, 올바르면 로그인 정보를 돌려준다. 틀리면 빈 값 */
    public Optional<MemberPrincipal> parse(String token) {
        try {
            Claims claims = Jwts.parser().verifyWith(key).build()
                    .parseSignedClaims(token)
                    .getPayload();
            return Optional.of(MemberPrincipal.fromToken(
                    Long.valueOf(claims.getSubject()),
                    claims.get("username", String.class),
                    Role.valueOf(claims.get("role", String.class))));
        } catch (JwtException | IllegalArgumentException e) {
            // 만료·위조·형식 오류. 토큰 원문은 로그에 남기지 않는다
            log.info("[AUDIT] 유효하지 않은 JWT: {}", e.getClass().getSimpleName());
            return Optional.empty();
        }
    }

    /** 토큰 수명(초). 로그인 응답에 알려 준다 */
    public long getExpirationSeconds() {
        return expiration.toSeconds();
    }
}
