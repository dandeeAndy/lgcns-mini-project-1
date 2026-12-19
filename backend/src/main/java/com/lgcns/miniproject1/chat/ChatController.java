package com.lgcns.miniproject1.chat;

import com.lgcns.miniproject1.chat.dto.ChatMessageResponse;
import com.lgcns.miniproject1.chat.dto.ChatRequest;
import com.lgcns.miniproject1.chat.dto.ChatRoomResponse;
import com.lgcns.miniproject1.common.ApiResponse;
import com.lgcns.miniproject1.common.PageResponse;
import com.lgcns.miniproject1.security.SecurityUtil;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

/** 학습 튜터 API. 회원번호는 요청에서 받지 않고 JWT에서만 꺼낸다 */
@Validated
@RestController
@RequestMapping("/api/chat")
@RequiredArgsConstructor
public class ChatController {

    private final ChatService chatService;
    private final ChatHistoryService chatHistoryService;

    /**
     * 질문 → 200 text/event-stream (progress·delta… → done 또는 error).
     * done에는 대화방 번호(roomId)·답·출처가 담긴다(toolName은 지금 쓰지 않아 늘 null). roomId 를 비우면 새 채팅.
     * 스트림을 열기 전의 오류(입력 400, 남의 방 404, AI 연결 실패 503·한도 429)는 공통 오류 JSON으로 돌려준다.
     */
    @PostMapping
    public SseEmitter ask(@Valid @RequestBody ChatRequest request) {
        return chatService.ask(SecurityUtil.currentMemberId(), request.question(), request.roomId());
    }

    /** 내 채팅 목록(사이드). 최근 대화 순 */
    @GetMapping("/rooms")
    public ResponseEntity<ApiResponse<PageResponse<ChatRoomResponse>>> rooms(
            @RequestParam(defaultValue = "0") @Min(0) int page,
            @RequestParam(defaultValue = "20") @Min(1) @Max(100) int size) {
        return ResponseEntity.ok(ApiResponse.ok(
                chatHistoryService.getRooms(SecurityUtil.currentMemberId(), page, size)));
    }

    /** 대화방 하나의 지난 대화. page 0이 가장 최근, 페이지 안은 오래된 것부터 */
    @GetMapping("/messages")
    public ResponseEntity<ApiResponse<PageResponse<ChatMessageResponse>>> messages(
            @RequestParam Long roomId,
            @RequestParam(defaultValue = "0") @Min(0) int page,
            @RequestParam(defaultValue = "50") @Min(1) @Max(100) int size) {
        return ResponseEntity.ok(ApiResponse.ok(
                chatHistoryService.getMessages(SecurityUtil.currentMemberId(), roomId, page, size)));
    }
}
