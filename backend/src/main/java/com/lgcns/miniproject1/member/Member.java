package com.lgcns.miniproject1.member;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import org.hibernate.annotations.CreationTimestamp;

import java.time.LocalDateTime;

/**
 * 회원 테이블(member).
 * 비밀번호는 원문이 아니라 BCrypt로 암호화한 값만 저장한다.
 * TIL 글(til_post, BE2), 대화방(chat_room), 대화기록(chat_message), 비밀번호 보안키(password_reset_key)가
 * member_id(외래키)로 이 회원을 가리킨다 → 회원 1 : N.
 * 관계는 "N 쪽에서만" 거는 단방향(@ManyToOne)이라 여기에는 목록 필드가 없다.
 */
@Entity
@Table(name = "member")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED) // JPA가 쓰는 기본생성자. 밖에서 빈 객체를 못 만들게 막는다.
public class Member {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY) // MariaDB AUTO_INCREMENT
    @Column(name = "member_id")
    private Long id;

    @Column(name = "username", nullable = false, unique = true, length = 20)
    private String username; // 로그인 아이디. 영문 소문자·숫자·_ 1~20자, 중복 불가

    @Column(name = "email", nullable = false, unique = true, length = 100)
    private String email; // 기획서: 100자 이하, 중복 불가

    @Column(name = "password", nullable = false, length = 100)
    private String password; // BCrypt 해시값(60자). 원래 비밀번호(8~20자)는 저장하지 않는다

    @Column(name = "nickname", nullable = false, length = 20)
    private String nickname; // 입력 규칙 2~20자 (앞뒤 공백 뺀 길이)

    @Enumerated(EnumType.STRING) // 숫자(0,1)가 아니라 "ROLE_USER" 글자로 저장
    @Column(name = "role", nullable = false, length = 20)
    private Role role;

    @CreationTimestamp // INSERT 될 때 현재 시각 자동 입력
    @Column(name = "created_at", nullable = false, updatable = false)
    private LocalDateTime createdAt;

    @Builder
    public Member(String username, String email, String password, String nickname, Role role) {
        this.username = username;
        this.email = email;
        this.password = password;
        this.nickname = nickname;
        this.role = (role != null) ? role : Role.ROLE_USER;
    }

    /** 비밀번호 재설정. 암호화된 값만 받는다 */
    public void changePassword(String encodedPassword) {
        this.password = encodedPassword;
    }

    public void changeNickname(String nickname) {
        this.nickname = nickname; // 트랜잭션 안에서 바꾸면 Dirty Checking으로 UPDATE 된다
    }
}
