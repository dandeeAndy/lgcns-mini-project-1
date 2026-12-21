package com.lgcns.miniproject1.member;

import com.lgcns.miniproject1.exception.BusinessException;
import com.lgcns.miniproject1.exception.ErrorCode;
import com.lgcns.miniproject1.til.event.TilDeletedEvent;
import jakarta.persistence.EntityManager;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

/**
 * 회원 탈퇴 (POST /api/members/me/withdraw).
 *
 * 회원 행에 외래키(member_id)로 묶인 데이터를 자식부터 지우고 마지막에 회원을 지운다.
 *   대화 메시지 → 대화방 → 비밀번호 재설정 보안키 → TIL 글 → 회원
 * 한 트랜잭션이라 중간에 실패하면 전부 되돌린다(일부만 지워진 회원이 남지 않는다).
 *
 * 글이 여러 개여도 쿼리 수가 늘지 않도록 JPQL 벌크 DELETE를 쓴다.
 * 벌크 쿼리는 영속성 컨텍스트를 거치지 않으므로, 회원 엔티티도 엔티티 삭제 대신 벌크로 지운다.
 *
 * AI 검색 색인: TIL 글을 지울 때 BE2가 쓰는 TilDeletedEvent를 글마다 발행한다.
 * 커밋이 끝난 뒤 TilIndexer가 AI 서비스에 색인 삭제를 요청한다(실패해도 탈퇴는 되돌리지 않고 로그만 남긴다).
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class MemberWithdrawalService {

    private final MemberRepository memberRepository;
    private final PasswordEncoder passwordEncoder;
    private final EntityManager entityManager;
    private final ApplicationEventPublisher eventPublisher;

    @Transactional
    public void withdraw(Long memberId, String rawPassword) {
        Member member = memberRepository.findById(memberId)
                .orElseThrow(() -> new BusinessException(ErrorCode.UNAUTHORIZED)); // 이미 탈퇴한 회원의 토큰
        if (!passwordEncoder.matches(rawPassword, member.getPassword())) {
            throw BusinessException.ofField(ErrorCode.WRONG_PASSWORD, "password");
        }

        List<Long> tilIds = entityManager
                .createQuery("SELECT t.id FROM TilPost t WHERE t.member.id = :memberId", Long.class)
                .setParameter("memberId", memberId)
                .getResultList();

        int messages = bulkDelete("DELETE FROM ChatMessage m WHERE m.member.id = :memberId", memberId);
        int rooms = bulkDelete("DELETE FROM ChatRoom r WHERE r.member.id = :memberId", memberId);
        bulkDelete("DELETE FROM PasswordResetKey k WHERE k.member.id = :memberId", memberId);
        int tils = bulkDelete("DELETE FROM TilPost t WHERE t.member.id = :memberId", memberId);
        bulkDelete("DELETE FROM Member m WHERE m.id = :memberId", memberId);

        tilIds.forEach(id -> eventPublisher.publishEvent(new TilDeletedEvent(id)));

        // 아이디·이메일 같은 개인정보는 남기지 않고 번호와 건수만 남긴다
        log.info("[AUDIT] 회원 탈퇴 memberId={} til={} chatRoom={} chatMessage={}", memberId, tils, rooms, messages);
    }

    private int bulkDelete(String jpql, Long memberId) {
        return entityManager.createQuery(jpql).setParameter("memberId", memberId).executeUpdate();
    }
}
