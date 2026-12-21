package com.lgcns.miniproject1.category;

import com.lgcns.miniproject1.category.dto.CategoryResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
@RequiredArgsConstructor
public class CategoryService {

    private final CategoryRepository categoryRepository;

    /** 과목 전체를 정해 둔 순서(sort_order)대로. 과목은 5개 정도로 고정이라 페이징하지 않는다 */
    @Transactional(readOnly = true)
    public List<CategoryResponse> getCategories() {
        return categoryRepository.findAllByOrderBySortOrderAsc().stream()
                .map(CategoryResponse::from) // 엔티티 → DTO
                .toList();
    }
}
