package com.lgcns.miniproject1.chat;

import com.lgcns.miniproject1.aiclient.AiChatRequest;
import com.lgcns.miniproject1.chat.dto.ChatMessageResponse;
import com.lgcns.miniproject1.chat.dto.ChatRoomResponse;
import com.lgcns.miniproject1.chat.dto.SourceResponse;
import com.lgcns.miniproject1.common.PageResponse;
import com.lgcns.miniproject1.exception.BusinessException;
import com.lgcns.miniproject1.exception.ErrorCode;
import com.lgcns.miniproject1.member.Member;
import com.lgcns.miniproject1.member.MemberRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageImpl;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import tools.jackson.core.JacksonException;
import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.ObjectMapper;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * 대화방(chat_room)과 대화 기록(chat_message) 저장·조회.
 * AI 호출(최대 30초)과 DB 저장을 나눠 두어서, AI를 기다리는 동안 DB 트랜잭션을 붙잡지 않는다.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class ChatHistoryService {

    private static final TypeReference<List<SourceResponse>> SOURCE_LIST = new TypeReference<>() {
    };

    private final ChatMessageRepository chatMessageRepository;
    private final ChatRoomRepository chatRoomRepository;
    private final MemberRepository memberRepository;
    private final ObjectMapper objectMapper;

    /**
     * AI에게 보낼 앞 대화 줄 수 상한(질문·답 100번). AI 서비스로 보내는 요청이 지나치게 커지지 않게 하는 안전 상한이다.
     * 모델이 읽을 수 있는 길이에 맞게 자르는 일은 AI 서비스가 한다(docs/api.md POST /internal/chat).
     */
    static final int HISTORY_MAX_MESSAGES = 200;

    /**
     * AI에게 보낼 앞 대화 글자 수 상한. 넘으면 오래된 줄부터 뺀다. 요청이 지나치게 커지지 않게 하는 안전 상한이며,
     * AI 서비스가 모델 기준으로 고를 수 있도록 AI 서비스의 예산(60,000자)보다 크게 둔다.
     */
    static final int HISTORY_MAX_CHARS = 120_000;

    /**
     * 이어서 물을 대화방이 내 것인지 확인하고(없거나 남의 것이면 404), AI에게 보낼 앞 대화를 돌려준다.
     * 그 방의 질문·답을 안전 상한(최근 200줄, 120,000자) 안에서 모두, 오래된 것부터. 글자 수가 넘으면 오래된 줄부터 뺀다.
     * 질문과 답은 늘 짝으로 저장되므로 맨 앞이 답(assistant)으로 시작하면 그 줄도 뺀다.
     */
    @Transactional(readOnly = true)
    public List<AiChatRequest.HistoryMessage> loadHistory(Long memberId, Long roomId) {
        findMyRoom(memberId, roomId);
        List<ChatMessage> recent = new ArrayList<>(chatMessageRepository.findByRoomIdOrderByCreatedAtDescIdDesc(roomId, PageRequest.of(0, HISTORY_MAX_MESSAGES)));
        Collections.reverse(recent); // 오래된 것부터

        int total = recent.stream().mapToInt(m -> m.getContent().length()).sum();
        while (!recent.isEmpty() && (total > HISTORY_MAX_CHARS || recent.get(0).getRole() == ChatRole.ASSISTANT)) {
            total -= recent.remove(0).getContent().length();
        }
        return recent.stream()
                .map(m -> new AiChatRequest.HistoryMessage(m.getRole() == ChatRole.USER ? "user" : "assistant", m.getContent()))
                .toList();
    }

    /**
     * 질문과 답을 한 트랜잭션으로 저장한다. 둘 중 하나만 남는 일이 없다.
     * roomId 가 없으면(새 채팅) 대화방을 새로 만든다. 저장한 대화방 번호를 돌려준다.
     */
    @Transactional
    public Long saveExchange(Long memberId, Long roomId, String question, String answer,
                             List<SourceResponse> sources, String toolName) {
        Member member = memberRepository.getReferenceById(memberId); // SELECT 없이 외래키만 쓰는 참조
        ChatRoom room = (roomId == null)
                ? chatRoomRepository.save(new ChatRoom(member, question))
                : findMyRoom(memberId, roomId);
        room.touch(); // Dirty Checking 으로 last_message_at UPDATE

        chatMessageRepository.save(ChatMessage.builder()
                .member(member).room(room).role(ChatRole.USER).content(question).build());
        chatMessageRepository.save(ChatMessage.builder()
                .member(member).room(room).role(ChatRole.ASSISTANT).content(answer)
                .sources(writeSources(sources)).toolName(toolName).build());
        return room.getId();
    }

    /** 내 채팅 목록. 최근에 대화한 방부터 */
    @Transactional(readOnly = true)
    public PageResponse<ChatRoomResponse> getRooms(Long memberId, int page, int size) {
        PageRequest pageable = PageRequest.of(page, size,
                Sort.by(Sort.Order.desc("lastMessageAt"), Sort.Order.desc("id")));
        return PageResponse.from(chatRoomRepository.findByMemberId(memberId, pageable).map(ChatRoomResponse::from));
    }

    private ChatRoom findMyRoom(Long memberId, Long roomId) {
        return chatRoomRepository.findByIdAndMemberId(roomId, memberId)
                .orElseThrow(() -> new BusinessException(ErrorCode.CHAT_ROOM_NOT_FOUND));
    }

    /**
     * 대화방 하나의 기록. page 0이 가장 최근 대화이고, 한 페이지 안에서는 오래된 것부터(화면 위→아래) 담는다.
     * 남의 대화방이면 404(있는지조차 알려 주지 않는다).
     * 화면은 page 0을 그대로 그리고, 위로 올리면 page 1, 2…를 불러와 위에 붙인다.
     */
    @Transactional(readOnly = true)
    public PageResponse<ChatMessageResponse> getMessages(Long memberId, Long roomId, int page, int size) {
        findMyRoom(memberId, roomId);
        PageRequest pageable = PageRequest.of(page, size,
                Sort.by(Sort.Order.desc("createdAt"), Sort.Order.desc("id")));
        Page<ChatMessageResponse> newestFirst = chatMessageRepository.findByRoomId(roomId, pageable)
                .map(this::toResponse);

        List<ChatMessageResponse> oldestFirst = new ArrayList<>(newestFirst.getContent());
        Collections.reverse(oldestFirst);
        return PageResponse.from(new PageImpl<>(oldestFirst, pageable, newestFirst.getTotalElements()));
    }

    private ChatMessageResponse toResponse(ChatMessage m) {
        return new ChatMessageResponse(m.getId(), m.getRole(), m.getContent(),
                readSources(m.getSources()), m.getToolName(), m.getCreatedAt());
    }

    private String writeSources(List<SourceResponse> sources) {
        if (sources == null || sources.isEmpty()) {
            return null;
        }
        return objectMapper.writeValueAsString(sources);
    }

    private List<SourceResponse> readSources(String json) {
        if (json == null || json.isBlank()) {
            return List.of();
        }
        try {
            return objectMapper.readValue(json, SOURCE_LIST);
        } catch (JacksonException e) {
            log.warn("[Chat] 저장된 출처 JSON을 읽지 못함: {}", e.getOriginalMessage());
            return List.of(); // 출처가 깨져도 대화는 보여 준다
        }
    }
}
