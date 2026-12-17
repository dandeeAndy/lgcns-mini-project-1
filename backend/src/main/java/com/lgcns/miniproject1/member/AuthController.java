package com.lgcns.miniproject1.member;

import com.lgcns.miniproject1.common.ApiResponse;
import com.lgcns.miniproject1.member.dto.AvailabilityResponse;
import com.lgcns.miniproject1.member.dto.CheckEmailRequest;
import com.lgcns.miniproject1.member.dto.CheckNicknameRequest;
import com.lgcns.miniproject1.member.dto.CheckUsernameRequest;
import com.lgcns.miniproject1.member.dto.FindIdRequest;
import com.lgcns.miniproject1.member.dto.FindIdResponse;
import com.lgcns.miniproject1.member.dto.LoginRequest;
import com.lgcns.miniproject1.member.dto.PasswordResetConfirmRequest;
import com.lgcns.miniproject1.member.dto.PasswordResetRequest;
import com.lgcns.miniproject1.member.dto.PasswordResetSentResponse;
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

/** 회원가입·중복 확인·로그인·아이디 찾기·비밀번호 재설정·로그아웃 API */
@Slf4j
@RestController
@RequestMapping("/api/auth")
@RequiredArgsConstructor
public class AuthController {

    private final AuthService authService;
    private final PasswordResetService passwordResetService;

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

    /*
     * 중복 확인 → 200 OK + {available: true/false}. 입력 규칙에 맞지 않으면 400.
     * 이메일이 주소창·접속 기록에 남지 않도록 셋 다 POST 본문으로 받는다.
     */
    @PostMapping("/check-username")
    public ResponseEntity<ApiResponse<AvailabilityResponse>> checkUsername(@Valid @RequestBody CheckUsernameRequest request) {
        return ResponseEntity.ok(ApiResponse.ok(authService.checkUsername(request)));
    }

    @PostMapping("/check-email")
    public ResponseEntity<ApiResponse<AvailabilityResponse>> checkEmail(@Valid @RequestBody CheckEmailRequest request) {
        return ResponseEntity.ok(ApiResponse.ok(authService.checkEmail(request)));
    }

    @PostMapping("/check-nickname")
    public ResponseEntity<ApiResponse<AvailabilityResponse>> checkNickname(@Valid @RequestBody CheckNicknameRequest request) {
        return ResponseEntity.ok(ApiResponse.ok(authService.checkNickname(request)));
    }

    /**
     * 아이디 찾기 → 200 OK + 가려진 아이디·이메일, 없으면 404.
     * 이메일이 주소창·접속 기록에 남지 않도록 GET이 아니라 POST 본문으로 받는다.
     */
    @PostMapping("/find-id")
    public ResponseEntity<ApiResponse<FindIdResponse>> findId(@Valid @RequestBody FindIdRequest request) {
        return ResponseEntity.ok(ApiResponse.ok(authService.findId(request)));
    }

    /** 비밀번호 찾기: 가입 이메일로 보안키 메일 보내기 → 200 OK + 가린 이메일, 없는 이메일 404, 메일 실패 503 */
    @PostMapping("/password-reset/request")
    public ResponseEntity<ApiResponse<PasswordResetSentResponse>> requestPasswordReset(@Valid @RequestBody PasswordResetRequest request) {
        return ResponseEntity.ok(ApiResponse.ok(passwordResetService.request(request)));
    }

    /** 비밀번호 재설정: 보안키 + 새 비밀번호 → 204 No Content, 보안키가 틀리거나 만료·사용됐으면 400 */
    @PostMapping("/password-reset/confirm")
    public ResponseEntity<Void> confirmPasswordReset(@Valid @RequestBody PasswordResetConfirmRequest request) {
        passwordResetService.confirm(request);
        return ResponseEntity.noContent().build();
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
