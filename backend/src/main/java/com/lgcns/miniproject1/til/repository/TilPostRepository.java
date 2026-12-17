package com.lgcns.miniproject1.til.repository;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.lgcns.miniproject1.til.entity.TilPost;

/**
 * TIL Repository.
 * 목록 카드에 과목 이름을 보여 줘야 하므로 모든 조회에서 과목을 JOIN FETCH 해서 N+1 을 없앤다.
 * fetch join 은 count 쿼리에 쓸 수 없으므로 countQuery 를 직접 지정한다.
 * 제목 검색어(:title)는 Service 가 % · _ 앞에 ! 를 붙여서 넘긴다 ( ESCAPE '!' ).
 */
public interface TilPostRepository extends JpaRepository<TilPost, Long> {

    //--------------------------------------------------------------------
    // 내 TIL 목록 ( 페이징 )
    //--------------------------------------------------------------------

    @Query(value = "SELECT t FROM TilPost t "
            + "JOIN FETCH t.category "
            + "WHERE t.member.id = :memberId",
            countQuery = "SELECT COUNT(t) FROM TilPost t WHERE t.member.id = :memberId")
    Page<TilPost> findByMemberId(@Param("memberId") Long memberId, Pageable pageable);

    //과목 필터
    @Query(value = "SELECT t FROM TilPost t "
            + "JOIN FETCH t.category "
            + "WHERE t.member.id = :memberId "
            + "AND t.category.id = :categoryId",
            countQuery = "SELECT COUNT(t) FROM TilPost t "
                    + "WHERE t.member.id = :memberId "
                    + "AND t.category.id = :categoryId")
    Page<TilPost> findByMemberIdAndCategoryId(@Param("memberId") Long memberId,
                                              @Param("categoryId") Long categoryId,
                                              Pageable pageable);

    //제목 검색 ( 대소문자 무시 )
    @Query(value = "SELECT t FROM TilPost t "
            + "JOIN FETCH t.category "
            + "WHERE t.member.id = :memberId "
            + "AND LOWER(t.title) LIKE LOWER(CONCAT('%', :title, '%')) ESCAPE '!'",
            countQuery = "SELECT COUNT(t) FROM TilPost t "
                    + "WHERE t.member.id = :memberId "
                    + "AND LOWER(t.title) LIKE LOWER(CONCAT('%', :title, '%')) ESCAPE '!'")
    Page<TilPost> findByMemberIdAndTitleContainingIgnoreCase(@Param("memberId") Long memberId,
                                                             @Param("title") String title,
                                                             Pageable pageable);

    //과목 필터 + 제목 검색
    @Query(value = "SELECT t FROM TilPost t "
            + "JOIN FETCH t.category "
            + "WHERE t.member.id = :memberId "
            + "AND t.category.id = :categoryId "
            + "AND LOWER(t.title) LIKE LOWER(CONCAT('%', :title, '%')) ESCAPE '!'",
            countQuery = "SELECT COUNT(t) FROM TilPost t "
                    + "WHERE t.member.id = :memberId "
                    + "AND t.category.id = :categoryId "
                    + "AND LOWER(t.title) LIKE LOWER(CONCAT('%', :title, '%')) ESCAPE '!'")
    Page<TilPost> findByMemberIdAndCategoryIdAndTitleContainingIgnoreCase(@Param("memberId") Long memberId,
                                                                          @Param("categoryId") Long categoryId,
                                                                          @Param("title") String title,
                                                                          Pageable pageable);

    //--------------------------------------------------------------------
    // 단건 조회 ( 소유자 검증은 Service 에서 한다 )
    //--------------------------------------------------------------------

    @Query("SELECT t FROM TilPost t JOIN FETCH t.category WHERE t.id = :id")
    Optional<TilPost> findByIdWithCategory(@Param("id") Long id);

    //--------------------------------------------------------------------
    // 색인 상태 ( indexed_at )
    //--------------------------------------------------------------------

    //기동 재색인 대상. 색인 요청에 과목 이름이 필요하므로 과목을 함께 가져온다
    @Query("SELECT t FROM TilPost t JOIN FETCH t.category WHERE t.indexedAt IS NULL ORDER BY t.id")
    List<TilPost> findAllNotIndexed();

    //본문을 읽지 않고 indexed_at 만 바꾼다. 영속성 컨텍스트와 어긋나지 않게 실행 뒤 비운다
    @Modifying(clearAutomatically = true)
    @Query("UPDATE TilPost t SET t.indexedAt = :indexedAt WHERE t.id = :id")
    int markIndexed(@Param("id") Long id, @Param("indexedAt") LocalDateTime indexedAt);
}
