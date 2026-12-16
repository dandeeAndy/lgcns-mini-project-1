package com.lgcns.miniproject1.chat;

import com.lgcns.miniproject1.chat.dto.ChatMessageResponse;
import com.lgcns.miniproject1.chat.dto.SourceResponse;
import com.lgcns.miniproject1.common.PageResponse;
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
 * 대화 기록(chat_message) 저장·조회.
 * AI 호출(최대 30초)과 DB 저장을 나눠 두어서, AI를 기다리는 동안 DB 트랜잭션을 붙잡지 않는다.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class ChatHistoryService {

    private static final TypeReference<List<SourceResponse>> SOURCE_LIST = new TypeReference<>() {
    };

    private final ChatMessageRepository chatMessageRepository;
    private final MemberRepository memberRepository;
    private final ObjectMapper objectMapper;

    /** 질문과 답을 한 트랜잭션으로 저장한다. 둘 중 하나만 남는 일이 없다 */
    @Transactional
    public void saveExchange(Long memberId, String question, String answer,
                             List<SourceResponse> sources, String toolName) {
        Member member = memberRepository.getReferenceById(memberId); // SELECT 없이 외래키만 쓰는 참조
        chatMessageRepository.save(ChatMessage.builder()
                .member(member).role(ChatRole.USER).content(question).build());
        chatMessageRepository.save(ChatMessage.builder()
                .member(member).role(ChatRole.ASSISTANT).content(answer)
                .sources(writeSources(sources)).toolName(toolName).build());
    }

    /**
     * 내 대화 기록. page 0이 가장 최근 대화이고, 한 페이지 안에서는 오래된 것부터(화면 위→아래) 담는다.
     * 화면은 page 0을 그대로 그리고, 위로 올리면 page 1, 2…를 불러와 위에 붙인다.
     */
    @Transactional(readOnly = true)
    public PageResponse<ChatMessageResponse> getMessages(Long memberId, int page, int size) {
        PageRequest pageable = PageRequest.of(page, size,
                Sort.by(Sort.Order.desc("createdAt"), Sort.Order.desc("id")));
        Page<ChatMessageResponse> newestFirst = chatMessageRepository.findByMemberId(memberId, pageable)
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
