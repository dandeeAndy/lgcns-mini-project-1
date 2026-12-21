package com.lgcns.miniproject1.til.controller;

import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.hasSize;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.BDDMockito.given;
import static org.mockito.BDDMockito.willThrow;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.authentication;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultHandlers.print;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.data.domain.PageImpl;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.http.MediaType;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.request.RequestPostProcessor;

import com.lgcns.miniproject1.exception.BusinessException;
import com.lgcns.miniproject1.exception.ErrorCode;
import com.lgcns.miniproject1.member.Role;
import com.lgcns.miniproject1.security.MemberPrincipal;
import com.lgcns.miniproject1.til.dto.TilDTO;
import com.lgcns.miniproject1.til.service.TilService;

/**
 * TilController 단위(슬라이스) 테스트
 *  - @WebMvcTest : Controller, ControllerAdvice 만 띄운다. Service 는 @MockitoBean 가짜 객체다.
 *  - Given : given(서비스.메서드(...)).willReturn(...)
 *  - When  : mockMvc.perform(get/post/put/delete ...)
 *  - Then  : andExpect(status(), jsonPath())
 *  - @WebMvcTest 는 SecurityConfig 를 불러오지 않고 Spring 기본 보안을 쓴다.
 *    로그인 사용자는 BE1 의 MemberPrincipal 을 넣은 인증으로 흉내 내고(SecurityUtil.currentMemberId() 가 읽는 값),
 *    기본 보안의 CSRF 검사를 통과하도록 csrf() 를 붙인다.
 */
@WebMvcTest(TilController.class)
class TilControllerTest {

    /** memberId 로 로그인한 요청. SecurityUtil.currentMemberId() 가 이 값을 돌려준다. */
    private static RequestPostProcessor loginAs(Long memberId) {
        MemberPrincipal principal = MemberPrincipal.fromToken(memberId, "member" + memberId, Role.ROLE_USER);
        RequestPostProcessor login = authentication(
                new UsernamePasswordAuthenticationToken(principal, null, principal.getAuthorities()));
        return request -> csrf().postProcessRequest(login.postProcessRequest(request));
    }

    @Autowired
    MockMvc mockMvc;

    @MockitoBean
    TilService tilService;

    // ===== 테스트용 응답 데이터 만들기 =====
    private TilDTO.Response jpaResponse() {
        return TilDTO.Response.builder()
                .id(10L).categoryId(3L).categoryName("DB")
                .title("JPA 연관관계와 N+1").content("## 문제")
                .studyDate(LocalDate.of(2026, 12, 3))
                .indexed(false)
                .createdAt(LocalDateTime.of(2026, 12, 3, 21, 0))
                .build();
    }

    private static String body(String title, String content, long categoryId, String studyDate) {
        return """
                {"title":"%s","content":"%s","categoryId":%d,"studyDate":"%s"}
                """.formatted(title, content, categoryId, studyDate);
    }

    // =====================================================================
    @Nested
    @DisplayName("GET /api/tils - 목록")
    class GetMyTils {

        @Test
        @DisplayName("과목·검색어·페이지를 넘기고, 기본 정렬은 학습 날짜 최신순 10개다")
        void getMyTils() throws Exception {
            TilDTO.SimpleResponse card = TilDTO.SimpleResponse.builder()
                    .id(10L).categoryId(3L).categoryName("DB").title("JPA 연관관계와 N+1")
                    .preview("## 문제").studyDate(LocalDate.of(2026, 12, 3)).build();
            given(tilService.getMyTils(eq(1L), eq(3L), eq("JPA"), isNull(), isNull(), any(Pageable.class)))
                    .willReturn(new PageImpl<>(List.of(card), PageRequest.of(1, 10), 11));

            mockMvc.perform(get("/api/tils").with(loginAs(1L))
                            .param("categoryId", "3").param("q", "JPA").param("page", "1"))
                    .andDo(print())
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.success").value(true))
                    .andExpect(jsonPath("$.data.content", hasSize(1)))
                    .andExpect(jsonPath("$.data.content[0].categoryName").value("DB"))
                    .andExpect(jsonPath("$.data.content[0].indexed").value(false))
                    .andExpect(jsonPath("$.data.page").value(1))
                    .andExpect(jsonPath("$.data.totalElements").value(11))
                    .andExpect(jsonPath("$.data.totalPages").value(2));

            ArgumentCaptor<Pageable> captor = ArgumentCaptor.forClass(Pageable.class);
            verify(tilService).getMyTils(eq(1L), eq(3L), eq("JPA"), isNull(), isNull(), captor.capture());
            assertPageable(captor.getValue(), 1);
        }

        @Test
        @DisplayName("조건이 없으면 0페이지부터 조회한다")
        void getMyTils_default() throws Exception {
            given(tilService.getMyTils(eq(1L), isNull(), isNull(), isNull(), isNull(), any(Pageable.class)))
                    .willReturn(new PageImpl<>(List.of(), PageRequest.of(0, 10), 0));

            mockMvc.perform(get("/api/tils").with(loginAs(1L)))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.data.content", hasSize(0)));

            ArgumentCaptor<Pageable> captor = ArgumentCaptor.forClass(Pageable.class);
            verify(tilService).getMyTils(eq(1L), isNull(), isNull(), isNull(), isNull(), captor.capture());
            assertPageable(captor.getValue(), 0);
        }

        @Test
        @DisplayName("학습 날짜 범위 from·to 를 LocalDate 로 바꿔 넘긴다")
        void getMyTils_dateRange() throws Exception {
            given(tilService.getMyTils(eq(1L), isNull(), isNull(),
                    eq(LocalDate.of(2026, 12, 1)), eq(LocalDate.of(2026, 12, 7)), any(Pageable.class)))
                    .willReturn(new PageImpl<>(List.of(), PageRequest.of(0, 10), 0));

            mockMvc.perform(get("/api/tils").with(loginAs(1L))
                            .param("from", "2026-12-01").param("to", "2026-12-07"))
                    .andExpect(status().isOk());

            verify(tilService).getMyTils(eq(1L), isNull(), isNull(),
                    eq(LocalDate.of(2026, 12, 1)), eq(LocalDate.of(2026, 12, 7)), any(Pageable.class));
        }

        @Test
        @DisplayName("날짜 형식이 틀리면 Service 를 부르지 않고 400 INVALID_INPUT")
        void getMyTils_badDate() throws Exception {
            mockMvc.perform(get("/api/tils").with(loginAs(1L)).param("from", "2026/12/01"))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.success").value(false))
                    .andExpect(jsonPath("$.code").value("INVALID_INPUT"));

            verify(tilService, never()).getMyTils(any(), any(), any(), any(), any(), any());
        }

        @Test
        @DisplayName("시작 날짜가 끝 날짜보다 늦으면 400 이고 data.errors.to 에 문구가 담긴다")
        void getMyTils_fromAfterTo() throws Exception {
            given(tilService.getMyTils(eq(1L), isNull(), isNull(), any(), any(), any(Pageable.class)))
                    .willThrow(BusinessException.ofField(ErrorCode.INVALID_INPUT, "to"));

            mockMvc.perform(get("/api/tils").with(loginAs(1L))
                            .param("from", "2026-12-15").param("to", "2026-12-03"))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.code").value("INVALID_INPUT"))
                    .andExpect(jsonPath("$.data.errors.to").exists());
        }

        private void assertPageable(Pageable pageable, int expectedPage) {
            assertThat(pageable.getPageNumber()).isEqualTo(expectedPage);
            assertThat(pageable.getPageSize()).isEqualTo(10);
            assertThat(pageable.getSort())
                    .isEqualTo(Sort.by(Sort.Direction.DESC, "studyDate", "id"));
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("GET /api/tils/{id} - 상세")
    class GetTil {

        @Test
        @DisplayName("본인 글이면 200")
        void getTil() throws Exception {
            given(tilService.getTil(1L, 10L)).willReturn(jpaResponse());

            mockMvc.perform(get("/api/tils/10").with(loginAs(1L)))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.data.title").value("JPA 연관관계와 N+1"))
                    .andExpect(jsonPath("$.data.studyDate").value("2026-12-03"))
                    .andExpect(jsonPath("$.data.updatedAt").doesNotExist());
        }

        @Test
        @DisplayName("남의 글이면 403 - 볼 수 없는 글입니다.")
        void getTil_forbidden() throws Exception {
            given(tilService.getTil(2L, 10L)).willThrow(new BusinessException(ErrorCode.TIL_FORBIDDEN));

            mockMvc.perform(get("/api/tils/10").with(loginAs(2L)))
                    .andExpect(status().isForbidden())
                    .andExpect(jsonPath("$.success").value(false))
                    .andExpect(jsonPath("$.message").value("볼 수 없는 글입니다."));
        }

        @Test
        @DisplayName("없는 글이면 404 - 글을 찾을 수 없습니다.")
        void getTil_notFound() throws Exception {
            given(tilService.getTil(1L, 99L)).willThrow(new BusinessException(ErrorCode.TIL_NOT_FOUND));

            mockMvc.perform(get("/api/tils/99").with(loginAs(1L)))
                    .andExpect(status().isNotFound())
                    .andExpect(jsonPath("$.message").value("글을 찾을 수 없습니다."));
        }

        @Test
        @DisplayName("로그인 정보가 없으면 401")
        void getTil_unauthorized() throws Exception {
            mockMvc.perform(get("/api/tils/10"))
                    .andExpect(status().isUnauthorized());
            verify(tilService, never()).getTil(any(), any());
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("POST /api/tils - 작성")
    class CreateTil {

        @Test
        @DisplayName("작성하면 201")
        void createTil() throws Exception {
            given(tilService.createTil(eq(1L), any(TilDTO.Request.class))).willReturn(jpaResponse());

            mockMvc.perform(post("/api/tils").with(loginAs(1L))
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body("JPA 연관관계와 N+1", "## 문제", 3, "2026-12-03")))
                    .andDo(print())
                    .andExpect(status().isCreated())
                    .andExpect(jsonPath("$.data.id").value(10))
                    .andExpect(jsonPath("$.data.indexed").value(false));
        }

        @Test
        @DisplayName("빈 제목이면 400 이고 서비스를 부르지 않는다")
        void createTil_blankTitle() throws Exception {
            mockMvc.perform(post("/api/tils").with(loginAs(1L))
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body("   ", "본문", 3, "2026-12-03")))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.message").value("입력값을 확인해주세요"))
                    .andExpect(jsonPath("$.data.errors.title").value("제목은 1자 이상 100자 이하로 입력하세요."));
            verify(tilService, never()).createTil(any(), any());
        }

        @Test
        @DisplayName("미래 학습 날짜면 400")
        void createTil_futureDate() throws Exception {
            String tomorrow = LocalDate.now().plusDays(1).toString();

            mockMvc.perform(post("/api/tils").with(loginAs(1L))
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body("제목", "본문", 3, tomorrow)))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.data.errors.studyDate")
                            .value("학습 날짜는 오늘 이전(오늘 포함)이어야 합니다."));
        }

        @Test
        @DisplayName("한글 본문 20,000자는 검사를 통과해 201")
        void createTil_maxKoreanContent() throws Exception {
            given(tilService.createTil(eq(1L), any(TilDTO.Request.class))).willReturn(jpaResponse());

            mockMvc.perform(post("/api/tils").with(loginAs(1L))
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body("제목", "가".repeat(20_000), 3, "2026-12-03")))
                    .andExpect(status().isCreated());
        }

        @Test
        @DisplayName("본문이 20,000자를 넘으면 400 이고 서비스를 부르지 않는다")
        void createTil_tooLongContent() throws Exception {
            mockMvc.perform(post("/api/tils").with(loginAs(1L))
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body("제목", "가".repeat(20_001), 3, "2026-12-03")))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.data.errors.content").value("본문은 1자 이상 20,000자 이하로 입력하세요."));
            verify(tilService, never()).createTil(any(), any());
        }

        @Test
        @DisplayName("과목이 없으면 400")
        void createTil_noCategory() throws Exception {
            mockMvc.perform(post("/api/tils").with(loginAs(1L))
                            .contentType(MediaType.APPLICATION_JSON)
                            .content("{\"title\":\"제목\",\"content\":\"본문\",\"studyDate\":\"2026-12-03\"}"))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.data.errors.categoryId").value("과목을 선택하세요."));
        }
    }

    // =====================================================================
    @Nested
    @DisplayName("PUT, DELETE /api/tils/{id} - 수정, 삭제")
    class UpdateAndDelete {

        @Test
        @DisplayName("수정하면 200")
        void updateTil() throws Exception {
            given(tilService.updateTil(eq(1L), eq(10L), any(TilDTO.Request.class))).willReturn(jpaResponse());

            mockMvc.perform(put("/api/tils/10").with(loginAs(1L))
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body("JPA 연관관계와 N+1", "## 문제", 3, "2026-12-03")))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.data.id").value(10));
        }

        @Test
        @DisplayName("남의 글을 수정하면 403")
        void updateTil_forbidden() throws Exception {
            given(tilService.updateTil(eq(2L), eq(10L), any(TilDTO.Request.class)))
                    .willThrow(new BusinessException(ErrorCode.TIL_FORBIDDEN));

            mockMvc.perform(put("/api/tils/10").with(loginAs(2L))
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body("제목", "본문", 3, "2026-12-03")))
                    .andExpect(status().isForbidden());
        }

        @Test
        @DisplayName("삭제하면 204")
        void deleteTil() throws Exception {
            mockMvc.perform(delete("/api/tils/10").with(loginAs(1L)))
                    .andExpect(status().isNoContent());
            verify(tilService).deleteTil(1L, 10L);
        }

        @Test
        @DisplayName("남의 글을 삭제하면 403")
        void deleteTil_forbidden() throws Exception {
            willThrow(new BusinessException(ErrorCode.TIL_FORBIDDEN)).given(tilService).deleteTil(2L, 10L);

            mockMvc.perform(delete("/api/tils/10").with(loginAs(2L)))
                    .andExpect(status().isForbidden());
        }
    }
}
