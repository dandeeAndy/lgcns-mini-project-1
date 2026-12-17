package com.lgcns.miniproject1.member;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import java.time.LocalDateTime;

import static org.assertj.core.api.Assertions.assertThat;

class PasswordResetKeyTest {

    @Test
    @DisplayName("만료 시각이 지나거나 한 번 쓰면 더는 쓸 수 없다")
    void usable() {
        LocalDateTime now = LocalDateTime.of(2026, 12, 16, 10, 0);
        PasswordResetKey key = new PasswordResetKey(null, "hash", now.plusMinutes(30));

        assertThat(key.isUsable(now.plusMinutes(29))).isTrue();
        assertThat(key.isUsable(now.plusMinutes(30))).isFalse();

        key.markUsed(now.plusMinutes(1));
        assertThat(key.isUsable(now.plusMinutes(2))).isFalse();
    }
}
