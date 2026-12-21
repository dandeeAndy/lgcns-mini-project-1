package com.lgcns.miniproject1.category;

import com.lgcns.miniproject1.category.dto.CategoryResponse;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.BDDMockito.given;

/** 과목 목록 Service 단위 테스트 (DB 없이 Repository를 가짜로) */
@ExtendWith(MockitoExtension.class)
class CategoryServiceTest {

    @Mock
    CategoryRepository categoryRepository;

    @InjectMocks
    CategoryService categoryService;

    @Test
    @DisplayName("Repository가 준 순서 그대로 이름만 DTO로 바꿔 돌려준다")
    void getCategories() {
        // given
        given(categoryRepository.findAllByOrderBySortOrderAsc())
                .willReturn(List.of(new Category("Java", 1), new Category("Spring", 2)));

        // when
        List<CategoryResponse> result = categoryService.getCategories();

        // then
        assertThat(result).extracting(CategoryResponse::name).containsExactly("Java", "Spring");
    }

    @Test
    @DisplayName("과목이 없으면 빈 목록")
    void empty() {
        given(categoryRepository.findAllByOrderBySortOrderAsc()).willReturn(List.of());

        assertThat(categoryService.getCategories()).isEmpty();
    }
}
