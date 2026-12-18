package com.lgcns.miniproject1.til.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatCode;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.BDDMockito.given;
import static org.mockito.BDDMockito.willAnswer;
import static org.mockito.BDDMockito.willThrow;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;

import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.List;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.HttpStatus;
import org.springframework.web.client.HttpServerErrorException;
import org.springframework.web.client.ResourceAccessException;

import com.lgcns.miniproject1.aiclient.AiClient;
import com.lgcns.miniproject1.aiclient.AiIndexRequest;
import com.lgcns.miniproject1.til.event.TilDeletedEvent;
import com.lgcns.miniproject1.til.event.TilSavedEvent;

/**
 * TilIndexer 단위 테스트 ( Mockito )
 *  - AiClient, TilService 는 가짜(Mock) 객체다. DB 와 AI 서비스를 띄우지 않는다.
 *  - 규칙 : 색인이 실패해도 예외를 밖으로 던지지 않고(글 저장·응답에 영향 없음), indexed_at 을 채우지 않는다.
 *  - 기동 재색인은 AI 서비스가 꺼져 있으면(isHealthy() 가 false) 건너뛴다.
 */
@ExtendWith(MockitoExtension.class)
class TilIndexerTest {

    @Mock
    AiClient aiClient;

    @Mock
    TilService tilService;

    @InjectMocks
    TilIndexer tilIndexer;

    private static TilSavedEvent savedEvent(Long postId) {
        return new TilSavedEvent(postId, 7L, "JPA 연관관계와 N+1", "DB", LocalDate.of(2026, 12, 3), "## 문제");
    }

    // =====================================================================
    @Nested
    @DisplayName("저장·수정 커밋 뒤 onSaved()")
    class OnSaved {

        @Test
        @DisplayName("docs/api.md 형식으로 색인을 요청하고, 성공하면 indexed_at 을 채운다")
        void onSaved_success() {
            tilIndexer.onSaved(savedEvent(42L));

            verify(aiClient).index(new AiIndexRequest(
                    42L, 7L, "JPA 연관관계와 N+1", "DB", "2026-12-03", "## 문제"));
            verify(tilService).markIndexed(42L);
        }

        @Test
        @DisplayName("AI 서비스가 실패하면 예외를 던지지 않고 indexed_at 도 채우지 않는다")
        void onSaved_aiFailure() {
            willThrow(new ResourceAccessException("Connection refused")).given(aiClient).index(any());

            assertThatCode(() -> tilIndexer.onSaved(savedEvent(42L))).doesNotThrowAnyException();
            verify(tilService, never()).markIndexed(anyLong());
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("삭제 커밋 뒤 onDeleted()")
    class OnDeleted {

        @Test
        @DisplayName("색인 삭제를 요청한다")
        void onDeleted_success() {
            tilIndexer.onDeleted(new TilDeletedEvent(42L));

            verify(aiClient).deleteIndex(42L);
        }

        @Test
        @DisplayName("AI 서비스가 실패해도 예외를 던지지 않는다")
        void onDeleted_aiFailure() {
            willThrow(new ResourceAccessException("Connection refused")).given(aiClient).deleteIndex(42L);

            assertThatCode(() -> tilIndexer.onDeleted(new TilDeletedEvent(42L))).doesNotThrowAnyException();
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("기동 재색인 reindexOnStartup()")
    class ReindexOnStartup {

        @Test
        @DisplayName("미색인 글을 하나씩 보내고, 하나가 실패해도 나머지는 계속한다")
        void reindex_continuesAfterFailure() {
            given(tilService.findNotIndexed()).willReturn(List.of(savedEvent(1L), savedEvent(2L), savedEvent(3L)));
            given(aiClient.isHealthy()).willReturn(true);
            //2번 글만 AI 서비스가 실패한다
            willAnswer(invocation -> {
                AiIndexRequest request = invocation.getArgument(0);
                if (request.postId() == 2L) {
                    throw new ResourceAccessException("timeout");
                }
                return null;
            }).given(aiClient).index(any());

            tilIndexer.reindexOnStartup();

            verify(aiClient, times(3)).index(any());
            verify(tilService).markIndexed(1L);
            verify(tilService, never()).markIndexed(2L);
            verify(tilService).markIndexed(3L);
        }

        @Test
        @DisplayName("미색인 글이 없으면 AI 서비스를 부르지 않는다")
        void reindex_nothingToDo() {
            given(tilService.findNotIndexed()).willReturn(List.of());

            tilIndexer.reindexOnStartup();

            verifyNoInteractions(aiClient);
        }

        @Test
        @DisplayName("AI 서비스가 꺼져 있으면 색인을 요청하지 않고 indexed_at 도 채우지 않는다")
        void reindex_skipsWhenAiDown() {
            given(tilService.findNotIndexed()).willReturn(List.of(savedEvent(1L), savedEvent(2L)));
            given(aiClient.isHealthy()).willReturn(false);

            assertThatCode(() -> tilIndexer.reindexOnStartup()).doesNotThrowAnyException();

            verify(aiClient, never()).index(any());
            verify(tilService, never()).markIndexed(anyLong());
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("실패 로그에 남기는 이유 failureReason()")
    class FailureReason {

        @Test
        @DisplayName("AI 서비스가 오류로 응답하면 상태 코드만 남기고 응답 본문은 남기지 않는다")
        void failureReason_httpError() {
            HttpServerErrorException error = new HttpServerErrorException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Service Unavailable", "{\"code\":\"AI_UNAVAILABLE\",\"message\":\"내부 오류\"}".getBytes(StandardCharsets.UTF_8),
                    StandardCharsets.UTF_8);

            assertThat(TilIndexer.failureReason(error)).isEqualTo("HTTP 503");
        }

        @Test
        @DisplayName("연결 실패·시간 초과면 예외 종류만 남긴다")
        void failureReason_connectionError() {
            ResourceAccessException error = new ResourceAccessException("I/O error on POST request for \"http://localhost:8000/internal/index\"");

            assertThat(TilIndexer.failureReason(error)).isEqualTo("ResourceAccessException");
        }
    }
}
