package com.lgcns.miniproject1.member.dto;

/**
 * 회원 입력 규칙 한곳 모음 (기획서 8.1).
 * 회원가입과 중복 확인이 같은 규칙을 쓰도록 여기서만 정한다. 규칙을 바꿀 때는 이 파일만 고치면 된다.
 */
public final class MemberRules {

    private MemberRules() {
    }

    public static final String USERNAME_REGEX = "^[a-z0-9]{4,20}$";
    public static final String USERNAME_REQUIRED = "아이디를 입력하세요.";
    public static final String USERNAME_MESSAGE = "아이디는 영문과 숫자로 4자 이상 20자 이하로 입력하세요.";

    public static final String EMAIL_REGEX = "^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$";
    public static final int EMAIL_MAX = 100;
    public static final String EMAIL_REQUIRED = "이메일을 입력하세요.";
    public static final String EMAIL_MESSAGE = "이메일 형식이 아닙니다.";
    public static final String EMAIL_SIZE_MESSAGE = "이메일은 100자 이하로 입력하세요.";

    public static final int NICKNAME_MIN = 2;
    public static final int NICKNAME_MAX = 20;
    public static final String NICKNAME_REQUIRED = "닉네임을 입력하세요.";
    public static final String NICKNAME_SIZE_MESSAGE = "닉네임은 2자 이상 20자 이하로 입력하세요.";
    public static final String NO_CONTROL_REGEX = "^[^\\p{Cntrl}]*$";
    public static final String NICKNAME_CONTROL_MESSAGE = "닉네임에 줄바꿈이나 제어 문자는 쓸 수 없어요.";
}
