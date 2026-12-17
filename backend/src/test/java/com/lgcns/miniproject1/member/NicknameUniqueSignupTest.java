package com.lgcns.miniproject1.member;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** 설정 하나(app.member.nickname-unique=false)로 닉네임 중복(가입·마이페이지 수정)을 다시 허용할 수 있는지 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:nicktest;MODE=MariaDB;DB_CLOSE_DELAY=-1",
        "spring.datasource.driver-class-name=org.h2.Driver",
        "spring.datasource.username=sa",
        "spring.datasource.password=",
        "spring.jpa.hibernate.ddl-auto=create-drop",
        "jwt.secret=test-only-secret-key-for-junit-0123456789abcdef",
        "app.cors.allowed-origins=http://localhost:3000",
        "app.member.nickname-unique=false"
})
@AutoConfigureMockMvc
class NicknameUniqueSignupTest {

    @Autowired
    MockMvc mockMvc;

    @Test
    @DisplayName("끄면 같은 닉네임으로도 가입된다")
    void duplicateNicknameAllowed() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"nick01\",\"email\":\"nick1@test.com\",\"nickname\":\"Lemon\",\"password\":\"password123\"}"))
                .andExpect(status().isCreated());
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"nick02\",\"email\":\"nick2@test.com\",\"nickname\":\"lemon\",\"password\":\"password123\"}"))
                .andExpect(status().isCreated());
    }

    @Test
    @DisplayName("끄면 마이페이지에서도 남이 쓰는 닉네임으로 바꿀 수 있다")
    void duplicateNicknameChangeAllowed() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                .content("{\"username\":\"nick03\",\"email\":\"nick3@test.com\",\"nickname\":\"공부왕\",\"password\":\"password123\"}"));
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                .content("{\"username\":\"nick04\",\"email\":\"nick4@test.com\",\"nickname\":\"열공러\",\"password\":\"password123\"}"));
        String token = com.jayway.jsonpath.JsonPath.read(mockMvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"nick04\",\"password\":\"password123\"}"))
                .andReturn().getResponse().getContentAsString(), "$.data.accessToken");
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch("/api/members/me/nickname")
                        .header("Authorization", "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON).content("{\"nickname\":\"공부왕\"}"))
                .andExpect(status().isOk());
    }
}
