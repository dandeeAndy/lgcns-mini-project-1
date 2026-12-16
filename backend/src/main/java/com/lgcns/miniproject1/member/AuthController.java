package com.lgcns.miniproject1.member;

import com.lgcns.miniproject1.common.ApiResponse;
import com.lgcns.miniproject1.member.dto.LoginRequest;
import com.lgcns.miniproject1.member.dto.LoginResponse;
import com.lgcns.miniproject1.member.dto.SignupRequest;
import com.lgcns.miniproject1.member.dto.SignupResponse;
import com.lgcns.miniproject1.security.SecurityUtil;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** 회원가입·로그인·로그아웃 API */
@Slf4j
@RestController
@RequestMapping("/api/auth")
@RequiredArgsConstructor
public class AuthController {

    private final AuthService authService;

    /** 회원가입 → 201 Created */
    @PostMapping("/signup")
    public ResponseEntity<ApiResponse<SignupResponse>> signup(@Valid @RequestBody SignupRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED).body(ApiResponse.ok(authService.signup(request)));
    }

    /** 로그인 → 200 OK + accessToken */
    @PostMapping("/login")
    public ResponseEntity<ApiResponse<LoginResponse>> login(@Valid @RequestBody LoginRequest request) {
        return ResponseEntity.ok(ApiResponse.ok(authService.login(request)));
    }

    /**
     * 로그아웃 → 204 No Content.
     * 서버는 세션을 저장하지 않으므로(JWT) 지울 것이 없다. 화면이 저장해 둔 토큰을 지우면 로그아웃이 끝난다.
     * 이 API는 로그인한 사람만 부를 수 있고, 누가 언제 로그아웃했는지 기록을 남긴다.
     */
    @PostMapping("/logout")
    public ResponseEntity<Void> logout() {
        log.info("[AUDIT] 로그아웃 memberId={}", SecurityUtil.currentMemberId());
        return ResponseEntity.noContent().build();
    }
}
