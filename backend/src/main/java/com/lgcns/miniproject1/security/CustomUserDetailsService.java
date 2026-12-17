package com.lgcns.miniproject1.security;

import com.lgcns.miniproject1.member.MemberRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * 로그인할 때 아이디로 회원을 찾아 Spring Security에 넘겨준다.
 * 없는 아이디여도 "비밀번호 틀림"과 같은 오류로 바뀌어 나가므로, 어느 아이디가 가입돼 있는지 밖에서 알 수 없다.
 */
@Service
@RequiredArgsConstructor
public class CustomUserDetailsService implements UserDetailsService {

    private final MemberRepository memberRepository;

    @Override
    @Transactional(readOnly = true)
    public UserDetails loadUserByUsername(String username) throws UsernameNotFoundException {
        return memberRepository.findByUsername(username)
                .map(MemberPrincipal::from)
                .orElseThrow(() -> new UsernameNotFoundException("가입하지 않은 아이디"));
    }
}
