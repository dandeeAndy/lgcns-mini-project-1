package com.lgcns.miniproject1.member;

import com.lgcns.miniproject1.exception.BusinessException;
import com.lgcns.miniproject1.exception.ErrorCode;
import com.lgcns.miniproject1.member.dto.FindIdResponse;
import com.lgcns.miniproject1.member.dto.PasswordResetConfirmRequest;
import com.lgcns.miniproject1.member.dto.PasswordResetRequest;
import com.lgcns.miniproject1.member.dto.PasswordResetSentResponse;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.time.LocalDateTime;
import java.util.HexFormat;

/**
 * 비밀번호 찾기(보안키 메일) → 비밀번호 재설정.
 * 보안키는 SecureRandom 으로 만든 10자(헷갈리는 0·O·1·I 제외)이고, DB에는 해시만 저장한다.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class PasswordResetService {

    private static final String KEY_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    private static final int KEY_LENGTH = 10;
    private static final SecureRandom RANDOM = new SecureRandom();

    private final MemberRepository memberRepository;
    private final PasswordResetKeyRepository resetKeyRepository;
    private final PasswordResetMailSender mailSender;
    private final PasswordEncoder passwordEncoder;

    @Value("${app.password-reset.expiration-minutes:30}")
    private long expirationMinutes;

    /**
     * 보안키 발급 + 메일 발송. 이전에 받은 보안키는 더 이상 못 쓰게 한다.
     * 메일 발송이 실패하면 예외로 트랜잭션이 되돌려져 보안키도 저장되지 않는다(503).
     */
    @Transactional
    public PasswordResetSentResponse request(PasswordResetRequest request) {
        Member member = memberRepository.findByEmail(request.email())
                .orElseThrow(() -> {
                    log.info("[AUDIT] 비밀번호 찾기: 일치하는 계정 없음");
                    return new BusinessException(ErrorCode.ACCOUNT_NOT_FOUND);
                });
        LocalDateTime now = LocalDateTime.now();
        resetKeyRepository.findByMemberIdAndUsedAtIsNull(member.getId()).forEach(old -> old.markUsed(now));

        String resetKey = newKey();
        resetKeyRepository.save(new PasswordResetKey(member, hash(resetKey), now.plusMinutes(expirationMinutes)));
        mailSender.send(member.getEmail(), member.getNickname(), resetKey, expirationMinutes);
        log.info("[AUDIT] 비밀번호 재설정 보안키 발급 memberId={}", member.getId());
        return new PasswordResetSentResponse(FindIdResponse.maskEmail(member.getEmail()), expirationMinutes);
    }

    /** 보안키 확인 → 새 비밀번호 저장(BCrypt) → 보안키 사용 처리 */
    @Transactional
    public void confirm(PasswordResetConfirmRequest request) {
        LocalDateTime now = LocalDateTime.now();
        PasswordResetKey resetKey = resetKeyRepository.findByKeyHash(hash(request.resetKey()))
                .filter(key -> key.isUsable(now))
                .orElseThrow(() -> {
                    log.info("[AUDIT] 비밀번호 재설정 실패: 보안키 불일치·만료·사용됨");
                    return BusinessException.ofField(ErrorCode.INVALID_RESET_KEY, "resetKey");
                });
        Member member = resetKey.getMember();
        member.changePassword(passwordEncoder.encode(request.newPassword())); // Dirty Checking 으로 UPDATE
        resetKey.markUsed(now);
        log.info("[AUDIT] 비밀번호 재설정 완료 memberId={}", member.getId());
    }

    private static String newKey() {
        StringBuilder sb = new StringBuilder(KEY_LENGTH);
        for (int i = 0; i < KEY_LENGTH; i++) {
            sb.append(KEY_CHARS.charAt(RANDOM.nextInt(KEY_CHARS.length())));
        }
        return sb.toString();
    }

    static String hash(String value) {
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(digest);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256을 쓸 수 없습니다", e);
        }
    }
}
