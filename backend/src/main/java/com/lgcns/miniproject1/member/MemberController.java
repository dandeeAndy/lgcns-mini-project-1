package com.lgcns.miniproject1.member;

import com.lgcns.miniproject1.common.ApiResponse;
import com.lgcns.miniproject1.member.dto.MemberResponse;
import com.lgcns.miniproject1.member.dto.UpdateNicknameRequest;
import jakarta.validation.Valid;
import com.lgcns.miniproject1.security.SecurityUtil;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/members")
@RequiredArgsConstructor
public class MemberController {

    private final MemberService memberService;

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
}
