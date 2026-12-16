package com.lgcns.miniproject1.exception;

import lombok.Getter;

/**
 * 업무 규칙을 어겼을 때 던지는 사용자 정의 예외.
 * GlobalExceptionHandler가 받아서 ErrorCode의 상태 코드와 문구로 응답한다.
 * field를 주면 그 칸 아래에 문구를 띄울 수 있게 data.errors에 담긴다(예: 중복 이메일 → email 칸).
 */
@Getter
public class BusinessException extends RuntimeException {

    private final ErrorCode errorCode;
    private final String field;

    public BusinessException(ErrorCode errorCode) {
        super(errorCode.getMessage());
        this.errorCode = errorCode;
        this.field = null;
    }

    /** detail: 로그와 응답 문구 뒤에 붙일 추가 정보 (예: 정렬할 수 없는 항목 이름) */
    public BusinessException(ErrorCode errorCode, String detail) {
        super(errorCode.getMessage() + " (" + detail + ")");
        this.errorCode = errorCode;
        this.field = null;
    }

    public static BusinessException ofField(ErrorCode errorCode, String field) {
        return new BusinessException(errorCode, field, true);
    }

    private BusinessException(ErrorCode errorCode, String field, boolean fieldError) {
        super(errorCode.getMessage());
        this.errorCode = errorCode;
        this.field = field;
    }
}
