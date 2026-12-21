package com.lgcns.miniproject1.member;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;
import org.hibernate.annotations.CreationTimestamp;

import java.time.LocalDateTime;

/**
 * 비밀번호 재설정 보안키 테이블(password_reset_key).
 * 메일로 보낸 보안키 원문은 저장하지 않고 SHA-256 해시만 저장한다(DB가 새도 보안키를 알 수 없게).
 * 발급 후 30분 동안만 쓸 수 있고, 한 번 쓰면(또는 새 보안키를 받으면) 다시 쓸 수 없다.
 */
@Entity
@Table(name = "password_reset_key")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class PasswordResetKey {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "password_reset_key_id")
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "member_id", nullable = false)
    private Member member;

    @Column(name = "key_hash", nullable = false, unique = true, length = 64)
    private String keyHash;

    @Column(name = "expires_at", nullable = false)
    private LocalDateTime expiresAt;

    @Column(name = "used_at")
    private LocalDateTime usedAt;

    @CreationTimestamp
    @Column(name = "created_at", nullable = false, updatable = false)
    private LocalDateTime createdAt;

    public PasswordResetKey(Member member, String keyHash, LocalDateTime expiresAt) {
        this.member = member;
        this.keyHash = keyHash;
        this.expiresAt = expiresAt;
    }

    /** 아직 안 썼고 만료 전이면 쓸 수 있다 */
    public boolean isUsable(LocalDateTime now) {
        return usedAt == null && now.isBefore(expiresAt);
    }

    /** 사용 처리(새 보안키를 받아 이전 것을 못 쓰게 할 때도 쓴다) */
    public void markUsed(LocalDateTime now) {
        this.usedAt = now;
    }
}
