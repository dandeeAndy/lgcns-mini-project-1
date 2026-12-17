package com.lgcns.miniproject1.member.dto;

/**
 * 회원 입력 규칙 한곳 모음 (피그마 회원가입 화면 기준, 2026-12-16 프런트와 확정).
 * 회원가입과 중복 확인이 같은 규칙을 쓰도록 여기서만 정한다. 규칙을 바꿀 때는 이 파일만 고치면 된다.
 */
public final class MemberRules {

    private MemberRules() {
    }

    public static final String USERNAME_REGEX = "^[a-z0-9_]{1,20}$";
    public static final String USERNAME_REQUIRED = "아이디를 입력하세요.";
    public static final String USERNAME_MESSAGE = "아이디는 영문 소문자, 숫자, _로 1자 이상 20자 이하로 입력하세요.";

    public static final String EMAIL_REGEX = "^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$";
    public static final int EMAIL_MAX = 100;
    public static final String EMAIL_REQUIRED = "이메일을 입력하세요.";
    public static final String EMAIL_MESSAGE = "이메일 형식이 아닙니다.";
    public static final String EMAIL_SIZE_MESSAGE = "이메일은 100자 이하로 입력하세요.";

    public static final int NICKNAME_MIN = 2;
    public static final int NICKNAME_MAX = 20;
    public static final String NICKNAME_REQUIRED = "닉네임을 입력하세요.";
    public static final String NICKNAME_SIZE_MESSAGE = "닉네임은 앞뒤 공백을 빼고 2자 이상 20자 이하로 입력하세요.";
    public static final String NO_CONTROL_REGEX = "^[^\\p{Cntrl}]*$";
    public static final String NICKNAME_CONTROL_MESSAGE = "닉네임에 줄바꿈이나 제어 문자는 쓸 수 없어요.";

    public static final int PASSWORD_MIN = 8;
    public static final int PASSWORD_MAX = 20;
    public static final String PASSWORD_REQUIRED = "비밀번호를 입력하세요.";
    public static final String PASSWORD_SIZE_MESSAGE = "비밀번호는 8자 이상 20자 이하로 입력하세요.";
    /** 키보드의 영문·숫자·특수문자(공백 포함)만. 한글 등은 BCrypt 72바이트 제한을 넘을 수 있어 막는다 */
    public static final String PASSWORD_CHARS_REGEX = "^[\\x20-\\x7E]*$";
    public static final String PASSWORD_CHARS_MESSAGE = "비밀번호는 영문, 숫자, 특수문자만 쓸 수 있어요.";
    /** 영문 1자 이상 + (숫자 또는 특수문자) 1자 이상 */
    public static final String PASSWORD_MIX_REGEX = "^(?=.*[A-Za-z])(?=.*[^A-Za-z]).*$";
    public static final String PASSWORD_MIX_MESSAGE = "비밀번호는 영문과 함께 숫자나 특수문자를 1자 이상 넣어 주세요.";
}
