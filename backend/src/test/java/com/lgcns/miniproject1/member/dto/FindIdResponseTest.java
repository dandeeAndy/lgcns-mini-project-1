package com.lgcns.miniproject1.member.dto;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

/** 아이디·이메일 가리기 규칙 단위 테스트 */
class FindIdResponseTest {

    @Test
    @DisplayName("아이디: 5자 이상은 앞뒤 2자, 4자는 앞뒤 1자만 보인다")
    void maskUsername() {
        assertThat(FindIdResponse.maskUsername("student23")).isEqualTo("st*****23");
        assertThat(FindIdResponse.maskUsername("abcde")).isEqualTo("ab*de");
        assertThat(FindIdResponse.maskUsername("abcd")).isEqualTo("a**d");
        assertThat(FindIdResponse.maskUsername("a")).isEqualTo("a");
        assertThat(FindIdResponse.maskUsername("ab")).isEqualTo("a*");
        assertThat(FindIdResponse.maskUsername("abc")).isEqualTo("a*c");
        assertThat(FindIdResponse.maskUsername("a".repeat(20))).hasSize(20).startsWith("aa").endsWith("aa");
    }

    @Test
    @DisplayName("이메일: @ 앞은 첫 글자만, 도메인은 그대로")
    void maskEmail() {
        assertThat(FindIdResponse.maskEmail("student@example.com")).isEqualTo("s***@example.com");
        assertThat(FindIdResponse.maskEmail("a@t.com")).isEqualTo("a***@t.com");
    }
}
