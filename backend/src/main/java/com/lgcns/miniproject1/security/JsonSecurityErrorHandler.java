package com.lgcns.miniproject1.security;

import com.lgcns.miniproject1.common.ApiResponse;
import com.lgcns.miniproject1.exception.ErrorCode;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.MediaType;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.security.web.AuthenticationEntryPoint;
import org.springframework.security.web.access.AccessDeniedHandler;
import org.springframework.stereotype.Component;
import tools.jackson.databind.ObjectMapper;

import java.io.IOException;
import java.nio.charset.StandardCharsets;

/**
 * Security 필터 단계에서 막힌 요청을 공통 응답 JSON으로 돌려준다.
 * 필터는 컨트롤러(@RestControllerAdvice)보다 먼저 실행되므로, 여기서 따로 처리해야 응답 모양이 같아진다.
 * - 로그인 안 됨 / 토큰 만료·위조 → 401
 * - 로그인은 했지만 권한 없음 → 403
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class JsonSecurityErrorHandler implements AuthenticationEntryPoint, AccessDeniedHandler {

    private final ObjectMapper objectMapper;

    @Override
    public void commence(HttpServletRequest request, HttpServletResponse response,
                         AuthenticationException authException) throws IOException {
        log.info("[AUDIT] 인증 없이 보호된 API 요청: {} {} from {}",
                request.getMethod(), request.getRequestURI(), request.getRemoteAddr());
        write(response, ErrorCode.UNAUTHORIZED);
    }

    @Override
    public void handle(HttpServletRequest request, HttpServletResponse response,
                       AccessDeniedException accessDeniedException) throws IOException {
        log.warn("[AUDIT] 권한 없는 요청: {} {} from {}",
                request.getMethod(), request.getRequestURI(), request.getRemoteAddr());
        write(response, ErrorCode.FORBIDDEN);
    }

    private void write(HttpServletResponse response, ErrorCode code) throws IOException {
        response.setStatus(code.getStatus().value());
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);
        response.setCharacterEncoding(StandardCharsets.UTF_8.name());
        response.getWriter().write(objectMapper.writeValueAsString(ApiResponse.fail(code)));
    }
}
