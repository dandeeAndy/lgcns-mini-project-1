package com.lgcns.miniproject1.til.service;

import java.util.List;

import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Component;
import org.springframework.transaction.event.TransactionPhase;
import org.springframework.transaction.event.TransactionalEventListener;

import com.lgcns.miniproject1.aiclient.AiClient;
import com.lgcns.miniproject1.aiclient.AiIndexRequest;
import com.lgcns.miniproject1.til.event.TilDeletedEvent;
import com.lgcns.miniproject1.til.event.TilSavedEvent;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;

/**
 * TIL 색인 담당 (CLAUDE.md 6.1, docs/api.md 내부 API 절).
 *  - 저장·수정 커밋 뒤 : AI 서비스 POST /internal/index → 성공(2xx)하면 indexed_at 을 채운다.
 *  - 삭제 커밋 뒤      : AI 서비스 DELETE /internal/index/{postId}
 *  - 서버 기동 때      : indexed_at 이 빈 글을 다시 색인한다.
 * 색인이 실패해도 글 저장은 되돌리지 않고, TIL API 응답도 바꾸지 않는다. 오류는 로그에만 남긴다.
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class TilIndexer {

    private final AiClient aiClient;
    private final TilService tilService;

    //커밋이 끝난 뒤에 실행된다. 롤백되면 실행되지 않으므로 저장되지 않은 글을 색인하지 않는다
    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
    public void onSaved(TilSavedEvent event) {
        index(event);
    }

    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
    public void onDeleted(TilDeletedEvent event) {
        try {
            aiClient.deleteIndex(event.postId());
        } catch (RuntimeException e) {
            log.warn("[TIL 색인 삭제 실패] postId={} : {}", event.postId(), e.getMessage());
        }
    }

    //서버가 요청을 받을 준비가 된 뒤에 미색인 글을 다시 보낸다
    @EventListener(ApplicationReadyEvent.class)
    public void reindexOnStartup() {
        List<TilSavedEvent> targets = tilService.findNotIndexed();
        if (targets.isEmpty()) {
            return;
        }
        long success = targets.stream().filter(this::index).count();
        log.info("[TIL 기동 재색인] {}건 중 {}건 성공", targets.size(), success);
    }

    /** 색인에 성공하면 true. 본문은 로그에 남기지 않는다. */
    boolean index(TilSavedEvent event) {
        try {
            aiClient.index(new AiIndexRequest(
                    event.postId(),
                    event.memberId(),
                    event.title(),
                    event.category(),
                    event.studyDate().toString(),   // YYYY-MM-DD
                    event.content()));
            tilService.markIndexed(event.postId());
            return true;
        } catch (RuntimeException e) {
            log.warn("[TIL 색인 실패] postId={} : {}", event.postId(), e.getMessage());
            return false;
        }
    }
}
