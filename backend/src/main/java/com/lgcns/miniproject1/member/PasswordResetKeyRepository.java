package com.lgcns.miniproject1.member;

import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface PasswordResetKeyRepository extends JpaRepository<PasswordResetKey, Long> {

    Optional<PasswordResetKey> findByKeyHash(String keyHash);           // 보안키 확인

    List<PasswordResetKey> findByMemberIdAndUsedAtIsNull(Long memberId); // 새 보안키를 받으면 이전 것을 못 쓰게
}
