package com.lgcns.miniproject1.category;

import com.lgcns.miniproject1.member.Role;
import com.lgcns.miniproject1.security.JwtTokenProvider;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.HttpHeaders;
import org.springframework.test.web.servlet.MockMvc;

import static org.hamcrest.Matchers.contains;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** 과목 목록 API: 서버가 켜질 때 들어간 기본 과목 5개를 순서대로, 로그인한 사람에게만 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:categorytest;MODE=MariaDB;DB_CLOSE_DELAY=-1",
        "spring.datasource.driver-class-name=org.h2.Driver",
        "spring.datasource.username=sa",
        "spring.datasource.password=",
        "spring.jpa.hibernate.ddl-auto=create-drop",
        "jwt.secret=test-only-secret-key-for-junit-0123456789abcdef",
        "jwt.expiration-minutes=60",
        "app.cors.allowed-origins=http://localhost:3000"
})
@AutoConfigureMockMvc
class CategoryApiIntegrationTest {

    @Autowired
    MockMvc mockMvc;

    @Autowired
    JwtTokenProvider jwtTokenProvider;

    @Test
    @DisplayName("로그인하면 기본 과목 5개를 sort_order 순서로 받는다")
    void getCategories() throws Exception {
        String token = jwtTokenProvider.createToken(1L, "lemon01", Role.ROLE_USER);

        mockMvc.perform(get("/api/categories").header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.data.length()").value(5))
                .andExpect(jsonPath("$.data[*].name", contains("Java", "Spring", "DB", "Frontend", "AI")))
                .andExpect(jsonPath("$.data[0].id").isNumber())
                .andExpect(jsonPath("$.data[0].sortOrder").doesNotExist());
    }

    @Test
    @DisplayName("토큰 없이 부르면 401 공통 응답")
    void unauthorized() throws Exception {
        mockMvc.perform(get("/api/categories"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.success").value(false))
                .andExpect(jsonPath("$.code").value("UNAUTHORIZED"));
    }
}
