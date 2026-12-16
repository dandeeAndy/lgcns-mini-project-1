package com.lgcns.miniproject1.chat;

import com.lgcns.miniproject1.chat.dto.ChatMessageResponse;
import com.lgcns.miniproject1.chat.dto.ChatRequest;
import com.lgcns.miniproject1.chat.dto.ChatResponse;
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

/** 학습 튜터 API. 회원번호는 요청에서 받지 않고 JWT에서만 꺼낸다 */
@Validated
@RestController
@RequestMapping("/api/chat")
@RequiredArgsConstructor
public class ChatController {

    private final ChatService chatService;
    private final ChatHistoryService chatHistoryService;

    /** 질문 → 200 OK + 대화방 번호·답·출처. roomId 를 비우면 새 채팅. 남의 방 404, AI 오류 429/503 */
    @PostMapping
    public ResponseEntity<ApiResponse<ChatResponse>> ask(@Valid @RequestBody ChatRequest request) {
        return ResponseEntity.ok(ApiResponse.ok(
                chatService.ask(SecurityUtil.currentMemberId(), request.question(), request.roomId())));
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
