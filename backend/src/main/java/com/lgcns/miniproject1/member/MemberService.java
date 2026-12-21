package com.lgcns.miniproject1.member;

import com.lgcns.miniproject1.exception.BusinessException;
import com.lgcns.miniproject1.exception.ErrorCode;
import com.lgcns.miniproject1.member.dto.MemberResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class MemberService {

    private final MemberRepository memberRepository;

    /** 닉네임 중복을 막을지 (가입과 같은 설정. .env 의 MEMBER_NICKNAME_UNIQUE=false 면 허용) */
    @Value("${app.member.nickname-unique:true}")
    private boolean nicknameUnique;

    @Transactional(readOnly = true)
    public MemberResponse getMe(Long memberId) {
        return memberRepository.findById(memberId)
                .map(MemberResponse::from)
                .orElseThrow(() -> new BusinessException(ErrorCode.UNAUTHORIZED)); // 토큰은 올바른데 회원이 없어진 경우 → 다시 로그인
    }

    /**
     * 마이페이지 닉네임 수정. 바뀐 내 정보를 돌려준다(화면이 헤더 닉네임을 바로 바꾼다).
     * 다른 회원이 쓰는 닉네임이면 409 DUPLICATE_NICKNAME(대소문자 무시). 내 지금 닉네임과 같은 값은 중복으로 보지 않는다.
     */
    @Transactional
    public MemberResponse changeNickname(Long memberId, String nickname) {
        Member member = memberRepository.findById(memberId)
                .orElseThrow(() -> new BusinessException(ErrorCode.UNAUTHORIZED));
        if (nicknameUnique && memberRepository.existsByNicknameIgnoreCaseAndIdNot(nickname, memberId)) {
            throw BusinessException.ofField(ErrorCode.DUPLICATE_NICKNAME, "nickname");
        }
        member.changeNickname(nickname); // Dirty Checking 으로 UPDATE
        return MemberResponse.from(member);
    }
}
