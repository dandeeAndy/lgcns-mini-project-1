package com.lgcns.miniproject1.member;

import com.lgcns.miniproject1.common.ApiResponse;
import com.lgcns.miniproject1.member.dto.MemberResponse;
import com.lgcns.miniproject1.member.dto.UpdateNicknameRequest;
import com.lgcns.miniproject1.member.dto.WithdrawRequest;
import jakarta.validation.Valid;
import com.lgcns.miniproject1.security.SecurityUtil;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/members")
@RequiredArgsConstructor
public class MemberController {

    private final MemberService memberService;
    private final MemberWithdrawalService memberWithdrawalService;

    /** 내 정보: 홈 헤더 닉네임, 로그인 상태 확인. 회원번호는 JWT에서만 꺼낸다 */
    @GetMapping("/me")
    @PreAuthorize("hasRole('USER')")
    public ResponseEntity<ApiResponse<MemberResponse>> me() {
        return ResponseEntity.ok(ApiResponse.ok(memberService.getMe(SecurityUtil.currentMemberId())));
    }

    /** 마이페이지 닉네임 수정 → 200 OK + 바뀐 내 정보. 규칙 위반 400, 다른 회원이 쓰는 닉네임 409 */
    @PatchMapping("/me/nickname")
    @PreAuthorize("hasRole('USER')")
    public ResponseEntity<ApiResponse<MemberResponse>> changeNickname(@Valid @RequestBody UpdateNicknameRequest request) {
        return ResponseEntity.ok(ApiResponse.ok(
                memberService.changeNickname(SecurityUtil.currentMemberId(), request.nickname())));
    }

    /**
     * 회원 탈퇴 → 204 No Content. 비밀번호를 한 번 더 확인하고, 내 TIL·대화 기록·보안키·AI 색인까지 지운다.
     * 비밀번호가 틀리면 400 WRONG_PASSWORD(password 칸 오류). 토큰은 서버에 저장하지 않으므로 화면이 쿠키를 지운다.
     * 비밀번호를 본문으로 받아야 해서 DELETE 대신 POST를 쓴다(본문 있는 DELETE는 프록시·도구마다 다르게 다뤄진다).
     */
    @PostMapping("/me/withdraw")
    @PreAuthorize("hasRole('USER')")
    public ResponseEntity<Void> withdraw(@Valid @RequestBody WithdrawRequest request) {
        memberWithdrawalService.withdraw(SecurityUtil.currentMemberId(), request.password());
        return ResponseEntity.noContent().build();
    }
}
