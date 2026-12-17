package com.lgcns.miniproject1.common;

import lombok.Getter;
import org.springframework.data.domain.Page;

import java.util.List;

/**
 * 목록(페이징) 응답. Page 객체를 그대로 내보내면 내부 정보가 많이 섞여서 필요한 값만 담는다.
 * page는 0부터 센다(API 규칙). 화면은 1부터 보여 준다.
 */
@Getter
public class PageResponse<T> {

    private final List<T> content;
    private final int page;
    private final int size;
    private final long totalElements;
    private final int totalPages;
    private final boolean first;
    private final boolean last;

    private PageResponse(Page<T> page) {
        this.content = page.getContent();
        this.page = page.getNumber();
        this.size = page.getSize();
        this.totalElements = page.getTotalElements();
        this.totalPages = page.getTotalPages();
        this.first = page.isFirst();
        this.last = page.isLast();
    }

    public static <T> PageResponse<T> from(Page<T> page) {
        return new PageResponse<>(page);
    }
}
