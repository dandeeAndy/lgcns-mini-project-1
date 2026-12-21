package com.lgcns.miniproject1.exception;

import lombok.Getter;
import org.springframework.http.HttpStatus;

/**
 * 오류 종류를 한곳에 모은 목록. 상태 코드와 화면에 보여 줄 문구를 같이 가진다.
 * 문구는 기획서 8.3 오류 문구 표를 따른다. 새 오류는 여기에만 추가한다(CLAUDE.md 6.2).
 */
@Getter
public enum ErrorCode {

    // ===== 공통 =====
    INVALID_INPUT(HttpStatus.BAD_REQUEST, "입력값을 확인해주세요"),
    UNAUTHORIZED(HttpStatus.UNAUTHORIZED, "로그인이 끝났어요. 다시 로그인해 주세요."),
    FORBIDDEN(HttpStatus.FORBIDDEN, "접근 권한이 없습니다."),
    NOT_FOUND(HttpStatus.NOT_FOUND, "요청한 주소를 찾을 수 없습니다."),
    METHOD_NOT_ALLOWED(HttpStatus.METHOD_NOT_ALLOWED, "지원하지 않는 요청 방식입니다."),
    UNSUPPORTED_MEDIA_TYPE(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "JSON 형식으로 보내 주세요."),
    DUPLICATE_VALUE(HttpStatus.CONFLICT, "이미 사용 중인 값입니다."),
    INTERNAL_ERROR(HttpStatus.INTERNAL_SERVER_ERROR, "서버에 문제가 생겼어요. 잠시 후 다시 시도해 주세요."),

    // ===== 회원·인증 (BE1) =====
    LOGIN_FAILED(HttpStatus.UNAUTHORIZED, "아이디 또는 비밀번호가 맞지 않습니다."),
    DUPLICATE_USERNAME(HttpStatus.CONFLICT, "이미 사용 중인 아이디입니다"),
    DUPLICATE_EMAIL(HttpStatus.CONFLICT, "이미 가입한 이메일입니다"),
    DUPLICATE_NICKNAME(HttpStatus.CONFLICT, "이미 사용 중인 닉네임입니다"),
    INVALID_RESET_KEY(HttpStatus.BAD_REQUEST, "보안키가 맞지 않거나 만료됐어요. 보안키를 다시 받아 주세요."),
    MAIL_UNAVAILABLE(HttpStatus.SERVICE_UNAVAILABLE, "메일을 보내지 못했어요. 잠시 후 다시 시도해 주세요."),
    PASSWORD_MISMATCH(HttpStatus.BAD_REQUEST, "비밀번호가 일치하지 않습니다."),
    ACCOUNT_NOT_FOUND(HttpStatus.NOT_FOUND, "입력한 이메일로 가입한 계정이 없어요. 이메일을 다시 확인해 주세요."),
    MEMBER_NOT_FOUND(HttpStatus.NOT_FOUND, "회원을 찾을 수 없습니다."),
    WRONG_PASSWORD(HttpStatus.BAD_REQUEST, "비밀번호가 맞지 않습니다."), // 탈퇴 확인. 401이면 화면이 로그인이 끝난 줄 알고 로그아웃시키므로 400

    // ===== 과목 =====
    CATEGORY_NOT_FOUND(HttpStatus.NOT_FOUND, "과목을 찾을 수 없습니다."),

    // ===== TIL 글 (BE2) =====
    CHAT_ROOM_NOT_FOUND(HttpStatus.NOT_FOUND, "대화를 찾을 수 없습니다."),
    TIL_NOT_FOUND(HttpStatus.NOT_FOUND, "글을 찾을 수 없습니다."),
    TIL_FORBIDDEN(HttpStatus.FORBIDDEN, "볼 수 없는 글입니다."),
    TIL_INVALID_SORT(HttpStatus.BAD_REQUEST, "정렬할 수 없는 항목입니다."),

    // ===== 학습 튜터 (AI 서비스 중계) =====
    AI_RATE_LIMITED(HttpStatus.TOO_MANY_REQUESTS, "질문이 몰려 잠시 후 다시 시도해 주세요."),
    AI_UNAVAILABLE(HttpStatus.SERVICE_UNAVAILABLE, "튜터가 지금 답할 수 없어요. 잠시 후 다시 시도해 주세요.");

    private final HttpStatus status;
    private final String message;

    ErrorCode(HttpStatus status, String message) {
        this.status = status;
        this.message = message;
    }
}
