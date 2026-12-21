package com.lgcns.miniproject1.category;


import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

/**
 * 서버가 켜질 때 한 번 실행된다(ApplicationRunner).
 * category 테이블이 비어 있으면 기본 과목 5개를 넣는다. 이미 있으면 아무것도 안 한다.
 */
@Slf4j
@Component
@RequiredArgsConstructor // final 필드를 받는 생성자를 만들어 줌 → 생성자 주입
public class CategoryInitializer implements ApplicationRunner {

    private static final List<String> DEFAULT_CATEGORIES = List.of("Java", "Spring", "DB", "Frontend", "AI");

    private final CategoryRepository categoryRepository;

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        if (categoryRepository.count() > 0) {
            return;
        }
        for (int i = 0; i < DEFAULT_CATEGORIES.size(); i++) {
            categoryRepository.save(new Category(DEFAULT_CATEGORIES.get(i), i + 1));
        }
        log.info("기본 과목 {}개를 추가했습니다: {}", DEFAULT_CATEGORIES.size(), DEFAULT_CATEGORIES);
    }
}
