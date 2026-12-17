package com.lgcns.miniproject1.member;

import com.lgcns.miniproject1.exception.BusinessException;
import com.lgcns.miniproject1.exception.ErrorCode;
import com.lgcns.miniproject1.member.dto.AvailabilityResponse;
import com.lgcns.miniproject1.member.dto.CheckEmailRequest;
import com.lgcns.miniproject1.member.dto.CheckNicknameRequest;
import com.lgcns.miniproject1.member.dto.CheckUsernameRequest;
import com.lgcns.miniproject1.member.dto.FindIdRequest;
import com.lgcns.miniproject1.member.dto.FindIdResponse;
import com.lgcns.miniproject1.member.dto.LoginRequest;
import com.lgcns.miniproject1.member.dto.LoginResponse;
import com.lgcns.miniproject1.member.dto.SignupRequest;
import com.lgcns.miniproject1.member.dto.SignupResponse;
import com.lgcns.miniproject1.security.JwtTokenProvider;
import com.lgcns.miniproject1.security.MemberPrincipal;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.AuthenticationException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.nio.charset.StandardCharsets;

/** 회원가입·로그인 업무 */
@Slf4j
@Service
@RequiredArgsConstructor
public class AuthService {

    private static final int MAX_PASSWORD_BYTES = 72;

    private final MemberRepository memberRepository;
    private final PasswordEncoder passwordEncoder;
    private final AuthenticationManager authenticationManager;
    private final JwtTokenProvider jwtTokenProvider;

    /**
     * 가입할 때 닉네임 중복을 막을지. 피그마("사용 가능해야 가입 가능")대로 기본 true.
     * 다시 허용하려면 .env 에 MEMBER_NICKNAME_UNIQUE=false 를 넣는다.
     */
    @Value("${app.member.nickname-unique:true}")
    private boolean nicknameUnique;

    /** 회원가입: 중복 검사 → 비밀번호 BCrypt 암호화 → 저장 */
    @Transactional
    public SignupResponse signup(SignupRequest request) {
        if (memberRepository.existsByUsername(request.username())) {
            throw BusinessException.ofField(ErrorCode.DUPLICATE_USERNAME, "username");
        }
        if (memberRepository.existsByEmail(request.email())) {
            throw BusinessException.ofField(ErrorCode.DUPLICATE_EMAIL, "email");
        }
        if (nicknameUnique && memberRepository.existsByNicknameIgnoreCase(request.nickname())) {
            throw BusinessException.ofField(ErrorCode.DUPLICATE_NICKNAME, "nickname");
        }
        Member member = memberRepository.save(Member.builder()
                .username(request.username())
                .email(request.email())
                .password(passwordEncoder.encode(request.password())) // 원래 비밀번호는 저장하지 않는다
                .nickname(request.nickname())
                .role(Role.ROLE_USER)
                .build());
        log.info("[AUDIT] 회원가입 memberId={}", member.getId());
        return SignupResponse.from(member);
    }

    /*
     * 중복 확인: 가입 화면의 "중복 확인" 버튼용. 쓸 수 있으면 available=true.
     * 확인한 뒤 가입 전에 누가 먼저 가져갈 수 있으므로, 가입할 때도 한 번 더 검사한다(위 signup).
     */
    @Transactional(readOnly = true)
    public AvailabilityResponse checkUsername(CheckUsernameRequest request) {
        return new AvailabilityResponse(!memberRepository.existsByUsername(request.username()));
    }

    @Transactional(readOnly = true)
    public AvailabilityResponse checkEmail(CheckEmailRequest request) {
        return new AvailabilityResponse(!memberRepository.existsByEmail(request.email()));
    }

    @Transactional(readOnly = true)
    public AvailabilityResponse checkNickname(CheckNicknameRequest request) {
        return new AvailabilityResponse(!memberRepository.existsByNicknameIgnoreCase(request.nickname()));
    }

    /** 아이디 찾기: 가입 이메일로 찾아 일부를 가린 아이디를 알려 준다 */
    @Transactional(readOnly = true)
    public FindIdResponse findId(FindIdRequest request) {
        Member member = memberRepository.findByEmail(request.email())
                .orElseThrow(() -> {
                    log.info("[AUDIT] 아이디 찾기: 일치하는 계정 없음");
                    return new BusinessException(ErrorCode.ACCOUNT_NOT_FOUND);
                });
        log.info("[AUDIT] 아이디 찾기 memberId={}", member.getId());
        return FindIdResponse.from(member);
    }

    /** 로그인: 아이디·비밀번호 확인 → JWT 발급 */
    @Transactional(readOnly = true)
    public LoginResponse login(LoginRequest request) {
        // BCrypt는 72바이트까지만 비교한다. 가입 규칙(영문·숫자·특수문자 20자)으로는 나올 수 없는 값이므로 바로 실패 처리
        if (request.password().getBytes(StandardCharsets.UTF_8).length > MAX_PASSWORD_BYTES) {
            log.info("[AUDIT] 로그인 실패: 비밀번호 길이 초과");
            throw new BusinessException(ErrorCode.LOGIN_FAILED);
        }
        Authentication authentication;
        try {
            authentication = authenticationManager.authenticate(
                    new UsernamePasswordAuthenticationToken(request.username(), request.password()));
        } catch (AuthenticationException e) {
            // 아이디가 없든 비밀번호가 틀리든 같은 문구로 답한다 (가입 여부를 알려 주지 않기 위해)
            log.info("[AUDIT] 로그인 실패: {}", e.getClass().getSimpleName());
            throw new BusinessException(ErrorCode.LOGIN_FAILED);
        }
        MemberPrincipal principal = (MemberPrincipal) authentication.getPrincipal();
        Member member = memberRepository.findById(principal.getMemberId())
                .orElseThrow(() -> new BusinessException(ErrorCode.LOGIN_FAILED));
        String token = jwtTokenProvider.createToken(member.getId(), member.getUsername(), member.getRole());
        log.info("[AUDIT] 로그인 성공 memberId={}", member.getId());
        return LoginResponse.bearer(token, jwtTokenProvider.getExpirationSeconds(), member.getNickname());
    }
}
