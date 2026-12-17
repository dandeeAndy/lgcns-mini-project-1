package com.lgcns.miniproject1.common;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.lgcns.miniproject1.exception.ErrorCode;
import lombok.Getter;

/**
 * 모든 API가 같은 모양으로 응답하기 위한 공통 응답.
 * <pre>
 * 성공: {"success": true, "data": {...}}
 * 실패: {"success": false, "code": "INVALID_INPUT", "message": "입력값을 확인해주세요",
 *        "data": {"errors": {"password": "비밀번호는 8자 이상 64자 이하로 입력하세요."}}}
 * </pre>
 * 값이 null인 칸(code, message, data)은 JSON에서 빠진다.
 */
@Getter
@JsonInclude(JsonInclude.Include.NON_NULL)
public class ApiResponse<T> {

    private final boolean success;
    private final String code;
    private final String message;
    private final T data;

    private ApiResponse(boolean success, String code, String message, T data) {
        this.success = success;
        this.code = code;
        this.message = message;
        this.data = data;
    }

    public static <T> ApiResponse<T> ok(T data) {
        return new ApiResponse<>(true, null, null, data);
    }

    public static <T> ApiResponse<T> fail(ErrorCode errorCode, String message, T data) {
        return new ApiResponse<>(false, errorCode.name(), message, data);
    }

    public static ApiResponse<Void> fail(ErrorCode errorCode) {
        return new ApiResponse<>(false, errorCode.name(), errorCode.getMessage(), null);
    }
}
