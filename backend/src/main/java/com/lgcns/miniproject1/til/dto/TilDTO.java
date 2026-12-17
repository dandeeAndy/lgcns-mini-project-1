package com.lgcns.miniproject1.til.dto;

import java.time.LocalDate;
import java.time.LocalDateTime;

import com.lgcns.miniproject1.til.entity.TilPost;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.PastOrPresent;
import jakarta.validation.constraints.Size;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

/**
 * TIL 요청·응답 DTO 모음 (수업 코드 StudentDTO 와 같은 구조).
 *  - Request        : 작성·수정 요청 (같은 폼을 쓰므로 하나로 둔다)
 *  - Response       : 상세 화면, 수정 폼
 *  - SimpleResponse : 목록 카드 (본문 대신 미리보기)
 */
public class TilDTO {

    /** 검증 규칙은 기획서 8.1 입력 제한을 따른다. */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    public static class Request {

        @NotBlank(message = "제목은 1자 이상 100자 이하로 입력하세요.")
        @Size(max = 100, message = "제목은 1자 이상 100자 이하로 입력하세요.")
        private String title;

        @NotBlank(message = "본문은 1자 이상 20,000자 이하로 입력하세요.")
        @Size(max = 20000, message = "본문은 1자 이상 20,000자 이하로 입력하세요.")
        private String content;

        @NotNull(message = "과목을 선택하세요.")
        private Long categoryId;

        @NotNull(message = "학습 날짜를 입력하세요.")
        @PastOrPresent(message = "학습 날짜는 오늘 이전(오늘 포함)이어야 합니다.")
        private LocalDate studyDate;
    }

    /** updatedAt 이 null 이면 수정한 적 없는 글이다 (화면의 "수정 MM/DD" 표시용). */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    public static class Response {
        private Long id;
        private Long categoryId;
        private String categoryName;
        private String title;
        private String content;
        private LocalDate studyDate;
        private boolean indexed;
        private LocalDateTime createdAt;
        private LocalDateTime updatedAt;

        public static Response fromEntity(TilPost post) {
            return Response.builder()
                    .id(post.getId())
                    .categoryId(post.getCategory().getId())
                    .categoryName(post.getCategory().getName())
                    .title(post.getTitle())
                    .content(post.getContent())
                    .studyDate(post.getStudyDate())
                    .indexed(post.isIndexed())
                    .createdAt(post.getCreatedAt())
                    .updatedAt(post.getUpdatedAt())
                    .build();
        }
    }

    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    public static class SimpleResponse {
        private static final int PREVIEW_LENGTH = 100;

        private Long id;
        private Long categoryId;
        private String categoryName;
        private String title;
        private String preview;
        private LocalDate studyDate;
        private boolean indexed;

        public static SimpleResponse fromEntity(TilPost post) {
            return SimpleResponse.builder()
                    .id(post.getId())
                    .categoryId(post.getCategory().getId())
                    .categoryName(post.getCategory().getName())
                    .title(post.getTitle())
                    .preview(preview(post.getContent()))
                    .studyDate(post.getStudyDate())
                    .indexed(post.isIndexed())
                    .build();
        }

        /** 줄바꿈·연속 공백을 한 칸으로 줄이고 앞 100자만 남긴다. */
        static String preview(String content) {
            String flat = content.replaceAll("\\s+", " ").strip();
            return flat.length() <= PREVIEW_LENGTH ? flat : flat.substring(0, PREVIEW_LENGTH) + "…";
        }
    }
}
