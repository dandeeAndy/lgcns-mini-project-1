package com.lgcns.miniproject1.category;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;

/**
 * 과목 테이블(category). 예: Java, Spring, DB, Frontend, AI.
 * 모든 회원이 같은 과목 목록을 함께 쓴다(목록 화면의 과목 칩, 작성 화면의 과목 선택).
 * TIL 글(til_post, BE2 담당)이 category_id로 과목을 가리킨다 → 과목 1 : 글 N.
 * 처음 서버를 켤 때 CategoryInitializer가 기본 과목을 넣어 준다.
 */
@Entity
@Table(name = "category")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class Category {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "category_id")
    private Long id;

    @Column(name = "name", nullable = false, unique = true, length = 30)
    private String name;

    @Column(name = "sort_order", nullable = false)
    private int sortOrder; // 칩을 보여 줄 순서

    public Category(String name, int sortOrder) {
        this.name = name;
        this.sortOrder = sortOrder;
    }
}
