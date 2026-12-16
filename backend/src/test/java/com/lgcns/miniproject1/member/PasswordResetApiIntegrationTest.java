package com.lgcns.miniproject1.member;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.MediaType;
import org.springframework.mail.MailSendException;
import org.springframework.mail.SimpleMailMessage;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.willThrow;
import static org.mockito.Mockito.clearInvocations;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** 비밀번호 찾기(보안키 메일) → 재설정. 메일 서버 대신 가짜 JavaMailSender 로 보낸 내용을 확인한다 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:resettest;MODE=MariaDB;DB_CLOSE_DELAY=-1",
        "spring.datasource.driver-class-name=org.h2.Driver",
        "spring.datasource.username=sa",
        "spring.datasource.password=",
        "spring.jpa.hibernate.ddl-auto=create-drop",
        "jwt.secret=test-only-secret-key-for-junit-0123456789abcdef",
        "app.cors.allowed-origins=http://localhost:3000"
})
@AutoConfigureMockMvc
class PasswordResetApiIntegrationTest {

    private static final Pattern KEY_IN_MAIL = Pattern.compile("보안키: ([A-Z0-9]{10})");

    @Autowired
    MockMvc mockMvc;

    @Autowired
    MemberRepository memberRepository;

    @Autowired
    PasswordResetKeyRepository resetKeyRepository;

    @MockitoBean
    JavaMailSender mailSender;

    @BeforeEach
    void setUp() throws Exception {
        resetKeyRepository.deleteAll();
        memberRepository.deleteAll();
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"student23\",\"email\":\"student@example.com\",\"nickname\":\"레몬\",\"password\":\"password123\"}"))
                .andExpect(status().isCreated());
    }

    private ResultActions requestKey(String email) throws Exception {
        return mockMvc.perform(post("/api/auth/password-reset/request").contentType(MediaType.APPLICATION_JSON)
                .content("{\"email\":\"" + email + "\"}"));
    }

    private String lastMailedKey() {
        ArgumentCaptor<SimpleMailMessage> captor = ArgumentCaptor.forClass(SimpleMailMessage.class);
        verify(mailSender, org.mockito.Mockito.atLeastOnce()).send(captor.capture());
        SimpleMailMessage mail = captor.getValue();
        assertThat(mail.getTo()).containsExactly("student@example.com");
        Matcher m = KEY_IN_MAIL.matcher(mail.getText());
        assertThat(m.find()).isTrue();
        return m.group(1);
    }

    private ResultActions confirm(String key, String newPassword) throws Exception {
        return mockMvc.perform(post("/api/auth/password-reset/confirm").contentType(MediaType.APPLICATION_JSON)
                .content("{\"resetKey\":\"" + key + "\",\"newPassword\":\"" + newPassword + "\",\"newPasswordConfirm\":\"" + newPassword + "\"}"));
    }

    private ResultActions login(String password) throws Exception {
        return mockMvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                .content("{\"username\":\"student23\",\"password\":\"" + password + "\"}"));
    }

    @Test
    @DisplayName("보안키 메일 → 재설정 204 → 새 비밀번호로만 로그인, DB에는 보안키 원문이 없음")
    void resetFlow() throws Exception {
        requestKey(" Student@Example.com ").andExpect(status().isOk())
                .andExpect(jsonPath("$.data.maskedEmail").value("s***@example.com"))
                .andExpect(jsonPath("$.data.expiresInMinutes").value(30));
        String key = lastMailedKey();
        assertThat(resetKeyRepository.findAll()).singleElement()
                .satisfies(saved -> assertThat(saved.getKeyHash()).hasSize(64).doesNotContain(key));

        confirm(" " + key.toLowerCase() + " ", "newpass!23").andExpect(status().isNoContent()); // 공백·소문자도 받아 줌
        login("newpass!23").andExpect(status().isOk());
        login("password123").andExpect(status().isUnauthorized());

        confirm(key, "another123").andExpect(status().isBadRequest()) // 한 번 쓴 보안키는 끝
                .andExpect(jsonPath("$.code").value("INVALID_RESET_KEY"))
                .andExpect(jsonPath("$.data.errors.resetKey").value("보안키가 맞지 않거나 만료됐어요. 보안키를 다시 받아 주세요."));
    }

    @Test
    @DisplayName("보안키를 다시 받으면 이전 보안키는 못 쓴다")
    void reissueInvalidatesOldKey() throws Exception {
        requestKey("student@example.com").andExpect(status().isOk());
        String oldKey = lastMailedKey();
        clearInvocations(mailSender);
        requestKey("student@example.com").andExpect(status().isOk());
        String newKey = lastMailedKey();

        confirm(oldKey, "newpass123").andExpect(status().isBadRequest());
        confirm(newKey, "newpass123").andExpect(status().isNoContent());
    }

    @Test
    @DisplayName("없는 이메일 404, 형식 오류 400, 메일 서버 오류 503이면 보안키도 저장 안 됨")
    void requestErrors() throws Exception {
        requestKey("nobody@example.com").andExpect(status().isNotFound())
                .andExpect(jsonPath("$.code").value("ACCOUNT_NOT_FOUND"));
        requestKey("not-email").andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.data.errors.email").value("이메일 형식이 아닙니다."));
        verify(mailSender, never()).send(any(SimpleMailMessage.class));

        willThrow(new MailSendException("SMTP down")).given(mailSender).send(any(SimpleMailMessage.class));
        requestKey("student@example.com").andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.code").value("MAIL_UNAVAILABLE"));
        assertThat(resetKeyRepository.count()).isZero();
    }

    @Test
    @DisplayName("틀린 보안키·약한 새 비밀번호·확인 불일치는 400, 비밀번호는 그대로")
    void confirmErrors() throws Exception {
        confirm("WRONGKEY99", "newpass123").andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value("INVALID_RESET_KEY"));

        requestKey("student@example.com").andExpect(status().isOk());
        String key = lastMailedKey();
        confirm(key, "abcdefgh").andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.data.errors.newPassword").value("비밀번호는 영문과 함께 숫자나 특수문자를 1자 이상 넣어 주세요."));
        mockMvc.perform(post("/api/auth/password-reset/confirm").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"resetKey\":\"" + key + "\",\"newPassword\":\"newpass123\",\"newPasswordConfirm\":\"newpass999\"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.data.errors.newPasswordConfirm").value("비밀번호가 일치하지 않습니다."));
        mockMvc.perform(post("/api/auth/password-reset/confirm").contentType(MediaType.APPLICATION_JSON).content("{}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.data.errors.resetKey").value("보안키를 입력하세요."));

        login("password123").andExpect(status().isOk());
    }
}
