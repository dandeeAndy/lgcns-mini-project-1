package com.lgcns.miniproject1.member;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** 가입 화면 "중복 확인" 버튼용 API: 아이디·이메일·닉네임 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:duptest;MODE=MariaDB;DB_CLOSE_DELAY=-1",
        "spring.datasource.driver-class-name=org.h2.Driver",
        "spring.datasource.username=sa",
        "spring.datasource.password=",
        "spring.jpa.hibernate.ddl-auto=create-drop",
        "jwt.secret=test-only-secret-key-for-junit-0123456789abcdef",
        "app.cors.allowed-origins=http://localhost:3000"
})
@AutoConfigureMockMvc
class DuplicateCheckApiIntegrationTest {

    @Autowired
    MockMvc mockMvc;

    @Autowired
    MemberRepository memberRepository;

    @BeforeEach
    void setUp() throws Exception {
        memberRepository.deleteAll();
        // 가입 API로 만든다(같은 규칙으로 다듬어 저장되는지까지 함께 확인)
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"lemon01\",\"email\":\"lemon@test.com\",\"nickname\":\"Lemon\",\"password\":\"password123\"}"))
                .andExpect(status().isCreated());
    }

    private ResultActions check(String field, String json) throws Exception {
        return mockMvc.perform(post("/api/auth/check-" + field).contentType(MediaType.APPLICATION_JSON).content(json));
    }

    @Test
    @DisplayName("이미 있으면 available=false, 없으면 true (로그인 없이 호출 가능)")
    void availability() throws Exception {
        check("username", "{\"username\":\"lemon01\"}").andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.data.available").value(false));
        check("username", "{\"username\":\"lemon02\"}").andExpect(jsonPath("$.data.available").value(true));
        check("email", "{\"email\":\"lemon@test.com\"}").andExpect(jsonPath("$.data.available").value(false));
        check("email", "{\"email\":\"new@test.com\"}").andExpect(jsonPath("$.data.available").value(true));
        check("nickname", "{\"nickname\":\"Lemon\"}").andExpect(jsonPath("$.data.available").value(false));
        check("nickname", "{\"nickname\":\"레몬2\"}").andExpect(jsonPath("$.data.available").value(true));
    }

    @Test
    @DisplayName("대소문자·앞뒤 공백은 가입과 같이 다듬은 뒤 비교")
    void normalized() throws Exception {
        check("username", "{\"username\":\"  LEMON01 \"}").andExpect(jsonPath("$.data.available").value(false));
        check("email", "{\"email\":\" Lemon@TEST.com \"}").andExpect(jsonPath("$.data.available").value(false));
        check("nickname", "{\"nickname\":\" lemon \"}").andExpect(jsonPath("$.data.available").value(false));
    }

    @Test
    @DisplayName("가입 규칙에 안 맞는 값은 400, 해당 칸 오류 문구")
    void invalid() throws Exception {
        check("username", "{\"username\":\"a-b\"}").andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value("INVALID_INPUT"))
                .andExpect(jsonPath("$.data.errors.username").value("아이디는 영문 소문자, 숫자, _로 1자 이상 20자 이하로 입력하세요."));
        check("username", "{\"username\":\"\"}").andExpect(status().isBadRequest());
        check("username", "{}").andExpect(status().isBadRequest());
        check("email", "{\"email\":\"not-email\"}").andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.data.errors.email").value("이메일 형식이 아닙니다."));
        check("nickname", "{\"nickname\":\" 가 \"}").andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.data.errors.nickname").value("닉네임은 앞뒤 공백을 빼고 2자 이상 20자 이하로 입력하세요."));
        check("nickname", "{\"nickname\":\"" + "가".repeat(21) + "\"}").andExpect(status().isBadRequest());
    }

    @Test
    @DisplayName("기본 설정에서는 같은 닉네임으로 가입하면 409")
    void nicknameDuplicateRejectedByDefault() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"lemon02\",\"email\":\"lemon2@test.com\",\"nickname\":\"Lemon\",\"password\":\"password123\"}"))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.code").value("DUPLICATE_NICKNAME"));
    }
}
