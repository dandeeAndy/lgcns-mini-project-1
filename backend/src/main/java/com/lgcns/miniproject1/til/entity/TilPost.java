package com.lgcns.miniproject1.til.entity;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.Objects;

import org.hibernate.annotations.CreationTimestamp;
import org.hibernate.annotations.DynamicUpdate;

import com.lgcns.miniproject1.category.Category;
import com.lgcns.miniproject1.member.Member;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Index;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.Lob;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import lombok.AccessLevel;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;

/**
 * TIL 글.
 * N:1 관계에서 N쪽인 TilPost 가 FK(member_id, category_id)를 가진다 (연관관계의 주인).
 * 생성은 Builder 로 하고, 수정은 setter 대신 update() 로만 한다.
 * ( 수정할 때 색인 시각(indexedAt)을 함께 비워야 하므로 값 변경을 한 메서드로 묶는다 )
 */
@Entity
@Table(name = "til_post",
        indexes = @Index(name = "idx_til_post_member_study_date", columnList = "member_id, study_date"))
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor(access = AccessLevel.PRIVATE)
@Builder
@Getter
@DynamicUpdate
public class TilPost {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "til_post_id")
    private Long id;

    //작성자. TIL 은 작성자만 볼 수 있다
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "member_id", nullable = false)
    private Member member;

    //과목 (Java, Spring, DB, Frontend, AI)
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "category_id", nullable = false)
    private Category category;

    @Column(nullable = false, length = 100)
    private String title;

    //마크다운 본문 (최대 20,000자)
    @Lob
    @Column(nullable = false)
    private String content;

    @Column(name = "study_date", nullable = false)
    private LocalDate studyDate;

    //벡터 색인이 끝난 시각. null 이면 아직 색인 전(또는 실패)이다
    @Column(name = "indexed_at")
    private LocalDateTime indexedAt;

    @CreationTimestamp
    @Column(name = "created_at", nullable = false, updatable = false)
    private LocalDateTime createdAt;

    //수정한 시각. null 이면 수정한 적 없음
    @Column(name = "updated_at")
    private LocalDateTime updatedAt;

    /** 글을 고치면 예전 색인은 맞지 않으므로 indexedAt 을 비워 다시 색인 대상이 되게 한다. */
    public void update(Category category, String title, String content, LocalDate studyDate) {
        this.category = category;
        this.title = title;
        this.content = content;
        this.studyDate = studyDate;
        this.updatedAt = LocalDateTime.now();
        this.indexedAt = null;
    }

    /** member 는 LAZY 프록시여도 getId() 는 추가 SELECT 없이 FK 값을 돌려준다. */
    public boolean isOwnedBy(Long memberId) {
        return memberId != null && Objects.equals(member.getId(), memberId);
    }

    public boolean isIndexed() {
        return indexedAt != null;
    }
}
