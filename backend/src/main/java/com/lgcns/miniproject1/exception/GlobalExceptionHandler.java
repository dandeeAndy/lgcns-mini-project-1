package com.lgcns.miniproject1.exception;

import com.lgcns.miniproject1.common.ApiResponse;
import jakarta.validation.ConstraintViolationException;
import lombok.extern.slf4j.Slf4j;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.validation.FieldError;
import org.springframework.web.HttpMediaTypeNotSupportedException;
import org.springframework.web.HttpRequestMethodNotSupportedException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.context.request.async.AsyncRequestNotUsableException;
import org.springframework.web.bind.MissingServletRequestParameterException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.HandlerMethodValidationException;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;
import org.springframework.web.servlet.resource.NoResourceFoundException;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * 모든 컨트롤러의 예외를 한곳에서 받아 같은 모양의 JSON으로 바꾼다.
 * 응답에는 스택트레이스나 SQL을 넣지 않고, 자세한 내용은 서버 로그에만 남긴다.
 * (로그인 안 됨·권한 없음 중 필터 단계에서 막히는 것은 security 패키지의 핸들러가 같은 모양으로 응답한다.)
 * Content-Type을 JSON으로 못 박아 둔다. 화면이 Accept: text/event-stream(학습 튜터)으로 보내도 오류는 JSON으로 간다.
 */
@Slf4j
@RestControllerAdvice
public class GlobalExceptionHandler {

    /** 업무 규칙 위반 (중복 아이디, 글 없음 등) */
    @ExceptionHandler(BusinessException.class)
    public ResponseEntity<ApiResponse<?>> handleBusiness(BusinessException e) {
        ErrorCode code = e.getErrorCode();
        log.info("[BusinessException] {} - {}", code.name(), e.getMessage());
        if (e.getField() != null) {
            Map<String, Object> data = Map.of("errors", Map.of(e.getField(), code.getMessage()));
            return ResponseEntity.status(code.getStatus()).contentType(MediaType.APPLICATION_JSON).body(ApiResponse.fail(code, code.getMessage(), data));
        }
        return ResponseEntity.status(code.getStatus()).contentType(MediaType.APPLICATION_JSON).body(ApiResponse.fail(code));
    }

    /** @Valid 검증 실패 → 400, 칸별 오류 문구를 data.errors에 담는다 */
    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<ApiResponse<?>> handleValidation(MethodArgumentNotValidException e) {
        Map<String, String> errors = new LinkedHashMap<>();
        for (FieldError fe : e.getBindingResult().getFieldErrors()) {
            errors.putIfAbsent(fe.getField(), fe.getDefaultMessage()); // 한 칸에 오류가 여러 개면 첫 번째만
        }
        e.getBindingResult().getGlobalErrors()
                .forEach(ge -> errors.putIfAbsent(ge.getObjectName(), ge.getDefaultMessage()));
        return badRequest(Map.of("errors", errors));
    }

    /** JSON 모양이 틀렸거나 본문이 없음 */
    @ExceptionHandler(HttpMessageNotReadableException.class)
    public ResponseEntity<ApiResponse<?>> handleNotReadable(HttpMessageNotReadableException e) {
        log.info("[BadRequest] 요청 본문을 읽을 수 없음: {}", e.getMostSpecificCause().getMessage());
        return badRequest(null);
    }

    /** 쿼리 파라미터 누락·타입 오류·범위 오류 (예: page=abc, size=1000) */
    @ExceptionHandler({MissingServletRequestParameterException.class, MethodArgumentTypeMismatchException.class,
            HandlerMethodValidationException.class, ConstraintViolationException.class})
    public ResponseEntity<ApiResponse<?>> handleBadParameter(Exception e) {
        log.info("[BadRequest] {}", e.getMessage());
        return badRequest(null);
    }

    /** DB 유일키 위반 (동시에 같은 아이디로 가입하는 등 서비스 검사를 지나친 경우) */
    @ExceptionHandler(DataIntegrityViolationException.class)
    public ResponseEntity<ApiResponse<?>> handleDataIntegrity(DataIntegrityViolationException e) {
        log.warn("[DataIntegrity] {}", e.getMostSpecificCause().getMessage());
        return error(ErrorCode.DUPLICATE_VALUE);
    }

    /** 컨트롤러 안에서 난 인증 예외 */
    @ExceptionHandler(AuthenticationException.class)
    public ResponseEntity<ApiResponse<?>> handleAuthentication(AuthenticationException e) {
        return error(ErrorCode.UNAUTHORIZED);
    }

    /** @PreAuthorize 등 메서드 보안에서 막힘 → 403 */
    @ExceptionHandler(AccessDeniedException.class)
    public ResponseEntity<ApiResponse<?>> handleAccessDenied(AccessDeniedException e) {
        log.warn("[AUDIT] 권한 없는 요청이 메서드 보안에서 막힘: {}", e.getMessage());
        return error(ErrorCode.FORBIDDEN);
    }

    /** Content-Type이 JSON이 아님 (예: text/plain, form 전송) → 415 */
    @ExceptionHandler(HttpMediaTypeNotSupportedException.class)
    public ResponseEntity<ApiResponse<?>> handleMediaType(HttpMediaTypeNotSupportedException e) {
        return error(ErrorCode.UNSUPPORTED_MEDIA_TYPE);
    }

    @ExceptionHandler(NoResourceFoundException.class)
    public ResponseEntity<ApiResponse<?>> handleNoResource(NoResourceFoundException e) {
        return error(ErrorCode.NOT_FOUND);
    }

    @ExceptionHandler(HttpRequestMethodNotSupportedException.class)
    public ResponseEntity<ApiResponse<?>> handleMethodNotSupported(HttpRequestMethodNotSupportedException e) {
        return error(ErrorCode.METHOD_NOT_ALLOWED);
    }

    /** 학습 튜터 답을 받는 중에 화면이 연결을 끊음. 보낼 곳이 없으므로 응답하지 않고 기록만 남긴다 */
    @ExceptionHandler(AsyncRequestNotUsableException.class)
    public void handleClientGone(AsyncRequestNotUsableException e) {
        log.info("[ClientGone] 화면이 응답을 받기 전에 연결을 끊음");
    }

    /** 예상하지 못한 오류 → 500. 원인은 로그에만 남긴다 */
    @ExceptionHandler(Exception.class)
    public ResponseEntity<ApiResponse<?>> handleUnexpected(Exception e) {
        log.error("[Unexpected] 처리하지 못한 예외", e);
        return error(ErrorCode.INTERNAL_ERROR);
    }

    private ResponseEntity<ApiResponse<?>> badRequest(Object data) {
        ErrorCode code = ErrorCode.INVALID_INPUT;
        return ResponseEntity.status(code.getStatus()).contentType(MediaType.APPLICATION_JSON).body(ApiResponse.fail(code, code.getMessage(), data));
    }

    private ResponseEntity<ApiResponse<?>> error(ErrorCode code) {
        return ResponseEntity.status(code.getStatus()).contentType(MediaType.APPLICATION_JSON).body(ApiResponse.fail(code));
    }
}
