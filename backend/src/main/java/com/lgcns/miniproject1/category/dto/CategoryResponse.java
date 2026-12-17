package com.lgcns.miniproject1.category.dto;

import com.lgcns.miniproject1.category.Category;

/** 과목 한 개. 화면의 과목 칩·과목 선택에 쓰는 값만 담는다 (엔티티를 그대로 내보내지 않는다) */
public record CategoryResponse(Long id, String name) {

    public static CategoryResponse from(Category category) {
        return new CategoryResponse(category.getId(), category.getName());
    }
}
