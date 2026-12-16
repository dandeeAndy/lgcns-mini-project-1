package com.lgcns.miniproject1.member.dto;

import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

import java.util.Locale;

/**
 * 회원가입 요청. 검사 규칙은 기획서 8.1 입력 규칙을 따른다(값은 MemberRules 한곳에서 관리).
 * 문구는 오류 응답의 data.errors.{칸 이름}으로 내려가 그 칸 아래에 표시된다.
 */
public record SignupRequest(
        @NotBlank(message = MemberRules.USERNAME_REQUIRED)
        @Pattern(regexp = MemberRules.USERNAME_REGEX, message = MemberRules.USERNAME_MESSAGE)
        String username,

        @NotBlank(message = MemberRules.EMAIL_REQUIRED)
        @Email(regexp = MemberRules.EMAIL_REGEX, message = MemberRules.EMAIL_MESSAGE)
        @Size(max = MemberRules.EMAIL_MAX, message = MemberRules.EMAIL_SIZE_MESSAGE)
        String email,

        @NotBlank(message = MemberRules.NICKNAME_REQUIRED)
        @Size(min = MemberRules.NICKNAME_MIN, max = MemberRules.NICKNAME_MAX, message = MemberRules.NICKNAME_SIZE_MESSAGE)
        @Pattern(regexp = MemberRules.NO_CONTROL_REGEX, message = MemberRules.NICKNAME_CONTROL_MESSAGE)
        String nickname,

        @NotBlank(message = "비밀번호를 입력하세요.")
        @Size(min = 8, max = 64, message = "비밀번호는 8자 이상 64자 이하로 입력하세요.")
        // 키보드의 영문·숫자·특수문자(공백 포함)는 모두 허용. 한글 등은 BCrypt 72바이트 제한을 넘을 수 있어 막는다
        @Pattern(regexp = "^[\\x20-\\x7E]*$", message = "비밀번호는 영문, 숫자, 특수문자만 쓸 수 있어요.")
        String password,

        String passwordConfirm // 선택: 화면이 먼저 검사한다. 보내면 서버도 한 번 더 확인한다
) {
    /**
     * 검사 전에 값을 다듬는다.
     * - 아이디·이메일: 앞뒤 공백 제거, 소문자로 통일 (Lemon01과 lemon01을 같은 아이디로 본다)
     * - 닉네임: 앞뒤 공백 제거 (" 레몬 " → "레몬"). 길이는 다듬은 뒤 기준
     * - 비밀번호: 공백도 비밀번호의 일부이므로 건드리지 않는다
     */
    public SignupRequest {
        username = (username == null) ? null : username.strip().toLowerCase(Locale.ROOT);
        email = (email == null) ? null : email.strip().toLowerCase(Locale.ROOT);
        nickname = (nickname == null) ? null : nickname.strip();
    }

    /** 비밀번호 확인 값을 보냈다면 같은지. 틀리면 data.errors.passwordConfirm 으로 내려간다 */
    @AssertTrue(message = "비밀번호가 일치하지 않습니다.")
    public boolean isPasswordConfirm() {
        return password == null || passwordConfirm == null || password.equals(passwordConfirm);
    }
}
