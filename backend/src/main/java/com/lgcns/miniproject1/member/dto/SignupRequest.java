package com.lgcns.miniproject1.member.dto;

import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

/**
 * 회원가입 요청. 검사 규칙은 기획서 8.1 입력 규칙을 따른다.
 * 문구는 오류 응답의 data.errors.{칸 이름}으로 내려가 그 칸 아래에 표시된다.
 */
public record SignupRequest(
        @NotBlank(message = "아이디를 입력하세요.")
        @Pattern(regexp = "^[A-Za-z0-9]{4,20}$", message = "아이디는 영문과 숫자로 4자 이상 20자 이하로 입력하세요.")
        String username,

        @NotBlank(message = "이메일을 입력하세요.")
        @Email(message = "이메일 형식이 아닙니다.")
        @Size(max = 100, message = "이메일은 100자 이하로 입력하세요.")
        String email,

        @NotBlank(message = "닉네임을 입력하세요.")
        @Size(min = 2, max = 20, message = "닉네임은 2자 이상 20자 이하로 입력하세요.")
        String nickname,

        @NotBlank(message = "비밀번호를 입력하세요.")
        @Size(min = 8, max = 64, message = "비밀번호는 8자 이상 64자 이하로 입력하세요.")
        String password,

        @NotBlank(message = "비밀번호를 한 번 더 입력하세요.")
        String passwordConfirm
) {
    /** 비밀번호 확인 칸이 같은지. 틀리면 data.errors.passwordConfirm 으로 내려간다 */
    @AssertTrue(message = "비밀번호가 일치하지 않습니다.")
    public boolean isPasswordConfirm() {
        return password == null || passwordConfirm == null || password.equals(passwordConfirm);
    }
}
