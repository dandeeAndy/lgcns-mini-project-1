package com.lgcns.miniproject1.member;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** 설정 하나(app.member.nickname-unique=true)로 닉네임 중복 가입을 막을 수 있는지 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:nicktest;MODE=MariaDB;DB_CLOSE_DELAY=-1",
        "spring.datasource.driver-class-name=org.h2.Driver",
        "spring.datasource.username=sa",
        "spring.datasource.password=",
        "spring.jpa.hibernate.ddl-auto=create-drop",
        "jwt.secret=test-only-secret-key-for-junit-0123456789abcdef",
        "app.cors.allowed-origins=http://localhost:3000",
        "app.member.nickname-unique=true"
})
@AutoConfigureMockMvc
class NicknameUniqueSignupTest {

    @Autowired
    MockMvc mockMvc;

    @Test
    @DisplayName("켜면 같은 닉네임(대소문자 무시)으로 가입 시 409 DUPLICATE_NICKNAME")
    void duplicateNicknameRejected() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"nick01\",\"email\":\"nick1@test.com\",\"nickname\":\"Lemon\",\"password\":\"password123\"}"))
                .andExpect(status().isCreated());
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"nick02\",\"email\":\"nick2@test.com\",\"nickname\":\"lemon\",\"password\":\"password123\"}"))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.code").value("DUPLICATE_NICKNAME"))
                .andExpect(jsonPath("$.data.errors.nickname").value("이미 사용 중인 닉네임입니다"));
    }
}
