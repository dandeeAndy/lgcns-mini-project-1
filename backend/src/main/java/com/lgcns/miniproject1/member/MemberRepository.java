package com.lgcns.miniproject1.member;

import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface MemberRepository extends JpaRepository<Member, Long> {

    // 쿼리 메서드: 이름만 보고 Spring Data JPA가 SQL을 만들어 준다
    Optional<Member> findByUsername(String username); // 로그인
    boolean existsByUsername(String username);        // 회원가입 때 중복 아이디 검사(409)
    Optional<Member> findByEmail(String email);       // 아이디 찾기
    boolean existsByEmail(String email);              // 회원가입 때 중복 이메일 검사(409)
    boolean existsByNicknameIgnoreCase(String nickname); // 닉네임 중복 확인 (영문 대소문자는 같은 닉네임으로 본다)

    boolean existsByNicknameIgnoreCaseAndIdNot(String nickname, Long id); // 닉네임 수정: 나를 뺀 다른 회원이 쓰는지
}
