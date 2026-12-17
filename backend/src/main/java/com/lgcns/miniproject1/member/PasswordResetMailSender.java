package com.lgcns.miniproject1.member;

import com.lgcns.miniproject1.exception.BusinessException;
import com.lgcns.miniproject1.exception.ErrorCode;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.mail.MailException;
import org.springframework.mail.SimpleMailMessage;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.stereotype.Component;

/**
 * 보안키 메일 보내기. 어디로 보낼지(Mailpit 또는 Gmail)는 application.properties 의 spring.mail.* 설정이 정한다.
 * 보안키는 로그에 남기지 않는다.
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class PasswordResetMailSender {

    private final JavaMailSender mailSender;

    @Value("${app.mail.from}")
    private String from;

    public void send(String to, String nickname, String resetKey, long expirationMinutes) {
        SimpleMailMessage message = new SimpleMailMessage();
        message.setFrom(from);
        message.setTo(to);
        message.setSubject("[TIL 학습 도우미] 비밀번호 재설정 보안키");
        message.setText("""
                %s님, 안녕하세요.

                비밀번호 재설정 보안키: %s

                비밀번호 재설정 화면에 이 보안키와 새 비밀번호를 넣어 주세요.
                보안키는 %d분 동안 쓸 수 있고, 한 번 쓰면 만료됩니다.
                직접 요청하지 않았다면 이 메일은 무시해도 됩니다.
                """.formatted(nickname, resetKey, expirationMinutes));
        try {
            mailSender.send(message);
        } catch (MailException e) {
            log.error("[MAIL] 보안키 메일 발송 실패: {}", e.getMessage());
            throw new BusinessException(ErrorCode.MAIL_UNAVAILABLE);
        }
    }
}
