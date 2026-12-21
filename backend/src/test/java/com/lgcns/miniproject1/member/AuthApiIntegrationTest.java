package com.lgcns.miniproject1.member;

import com.jayway.jsonpath.JsonPath;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.web.servlet.MockMvc;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.options;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * 회원가입 → 로그인(JWT) → 보호된 API → 로그아웃 흐름을 실제 Security 필터까지 거쳐 확인한다.
 * DB는 H2 메모리 DB를 쓰므로 MariaDB 없이 돌아간다. JWT 비밀키도 테스트 전용 값이다.
 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:authtest;MODE=MariaDB;DB_CLOSE_DELAY=-1",
        "spring.datasource.driver-class-name=org.h2.Driver",
        "spring.datasource.username=sa",
        "spring.datasource.password=",
        "spring.jpa.hibernate.ddl-auto=create-drop",
        "jwt.secret=test-only-secret-key-for-junit-0123456789abcdef",
        "jwt.expiration-minutes=60",
        "app.cors.allowed-origins=http://localhost:3000"
})
@AutoConfigureMockMvc
class AuthApiIntegrationTest {

    @Autowired
    MockMvc mockMvc;

    @Autowired
    MemberRepository memberRepository;

    @Autowired
    PasswordEncoder passwordEncoder;

    @BeforeEach
    void cleanUp() {
        memberRepository.deleteAll();
    }

    private static String signupJson(String username, String email, String nickname, String password, String confirm) {
        String confirmPart = (confirm == null) ? "" : ",\"passwordConfirm\":\"%s\"".formatted(confirm); // null 이면 보내지 않음
        return """
                {"username":"%s","email":"%s","nickname":"%s","password":"%s"%s}
                """.formatted(username, email, nickname, password, confirmPart);
    }

    private void signup(String username, String email) throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson(username, email, username, "password123", "password123"))) // 닉네임 중복 불가라 아이디를 닉네임으로
                .andExpect(status().isCreated());
    }

    private String loginAndGetToken(String username, String password) throws Exception {
        String body = mockMvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"%s\",\"password\":\"%s\"}".formatted(username, password)))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        return JsonPath.read(body, "$.data.accessToken");
    }

    @Test
    @DisplayName("회원가입 성공: 201, 비밀번호는 BCrypt 해시로 저장")
    void signupSuccess() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon01", "lemon@test.com", "레몬", "password123", "password123")))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.data.id").isNumber())
                .andExpect(jsonPath("$.data.username").value("lemon01"))
                .andExpect(jsonPath("$.data.nickname").value("레몬"))
                .andExpect(jsonPath("$.data.password").doesNotExist());

        Member saved = memberRepository.findByUsername("lemon01").orElseThrow();
        assertThat(saved.getPassword()).isNotEqualTo("password123").startsWith("$2");
        assertThat(passwordEncoder.matches("password123", saved.getPassword())).isTrue();
        assertThat(saved.getRole()).isEqualTo(Role.ROLE_USER);
    }

    @Test
    @DisplayName("회원가입 입력 오류: 400, 칸별 오류 문구")
    void signupValidation() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("a!", "not-email", "레", "abc12", "abc12")))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.success").value(false))
                .andExpect(jsonPath("$.code").value("INVALID_INPUT"))
                .andExpect(jsonPath("$.message").value("입력값을 확인해주세요"))
                .andExpect(jsonPath("$.data.errors.username").exists())
                .andExpect(jsonPath("$.data.errors.email").value("이메일 형식이 아닙니다."))
                .andExpect(jsonPath("$.data.errors.nickname").value("닉네임은 앞뒤 공백을 빼고 2자 이상 20자 이하로 입력하세요."))
                .andExpect(jsonPath("$.data.errors.password").value("비밀번호는 8자 이상 20자 이하로 입력하세요."));
    }

    @Test
    @DisplayName("비밀번호 확인이 다르면 400, passwordConfirm 칸 오류")
    void signupPasswordMismatch() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon01", "lemon@test.com", "레몬", "password123", "password999")))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.data.errors.passwordConfirm").value("비밀번호가 일치하지 않습니다."));
    }

    @Test
    @DisplayName("비밀번호 확인 값은 보내지 않아도 가입된다 (화면에서 먼저 검사)")
    void signupWithoutPasswordConfirm() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"lemon01\",\"email\":\"lemon@test.com\",\"nickname\":\"레몬\",\"password\":\"password123\"}"))
                .andExpect(status().isCreated());
    }

    @Test
    @DisplayName("중복 아이디·이메일: 409, 해당 칸 아래 문구")
    void signupDuplicate() throws Exception {
        signup("lemon01", "lemon@test.com");

        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon01", "other@test.com", "레몬2", "password123", "password123")))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.code").value("DUPLICATE_USERNAME"))
                .andExpect(jsonPath("$.data.errors.username").value("이미 사용 중인 아이디입니다"));

        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon02", "lemon@test.com", "레몬2", "password123", "password123")))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.code").value("DUPLICATE_EMAIL"))
                .andExpect(jsonPath("$.data.errors.email").value("이미 가입한 이메일입니다"));
    }

    @Test
    @DisplayName("로그인 성공: JWT 발급 → 내 정보 조회 200")
    void loginAndMe() throws Exception {
        signup("lemon01", "lemon@test.com");
        String token = loginAndGetToken("lemon01", "password123");
        assertThat(token).isNotBlank();

        mockMvc.perform(get("/api/members/me").header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.username").value("lemon01"))
                .andExpect(jsonPath("$.data.email").value("lemon@test.com"))
                .andExpect(jsonPath("$.data.nickname").value("lemon01"));
    }

    @Test
    @DisplayName("로그인 실패: 틀린 비밀번호와 없는 아이디 모두 같은 401 문구")
    void loginFail() throws Exception {
        signup("lemon01", "lemon@test.com");

        for (String body : new String[]{
                "{\"username\":\"lemon01\",\"password\":\"wrongpass1\"}",
                "{\"username\":\"nobody99\",\"password\":\"password123\"}"}) {
            mockMvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON).content(body))
                    .andExpect(status().isUnauthorized())
                    .andExpect(jsonPath("$.success").value(false))
                    .andExpect(jsonPath("$.code").value("LOGIN_FAILED"))
                    .andExpect(jsonPath("$.message").value("아이디 또는 비밀번호가 맞지 않습니다."));
        }
    }

    @Test
    @DisplayName("토큰 없이·위조 토큰으로 보호된 API: 401 공통 응답")
    void protectedApiWithoutToken() throws Exception {
        mockMvc.perform(get("/api/members/me"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.success").value(false))
                .andExpect(jsonPath("$.code").value("UNAUTHORIZED"))
                .andExpect(jsonPath("$.message").value("로그인이 끝났어요. 다시 로그인해 주세요."));

        signup("lemon01", "lemon@test.com");
        String token = loginAndGetToken("lemon01", "password123");
        String tampered = token.substring(0, token.length() - 2) + (token.endsWith("AA") ? "BB" : "AA");
        mockMvc.perform(get("/api/members/me").header(HttpHeaders.AUTHORIZATION, "Bearer " + tampered))
                .andExpect(status().isUnauthorized());
    }

    @Test
    @DisplayName("로그아웃: 로그인한 사람은 204, 토큰 없으면 401")
    void logout() throws Exception {
        mockMvc.perform(post("/api/auth/logout")).andExpect(status().isUnauthorized());

        signup("lemon01", "lemon@test.com");
        String token = loginAndGetToken("lemon01", "password123");
        mockMvc.perform(post("/api/auth/logout").header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isNoContent());
    }

    @Test
    @DisplayName("CORS: 허용한 화면 주소만 통과")
    void cors() throws Exception {
        mockMvc.perform(options("/api/auth/login")
                        .header(HttpHeaders.ORIGIN, "http://localhost:3000")
                        .header(HttpHeaders.ACCESS_CONTROL_REQUEST_METHOD, "POST"))
                .andExpect(status().isOk())
                .andExpect(header().string(HttpHeaders.ACCESS_CONTROL_ALLOW_ORIGIN, "http://localhost:3000"));

        mockMvc.perform(options("/api/auth/login")
                        .header(HttpHeaders.ORIGIN, "http://evil.example.com")
                        .header(HttpHeaders.ACCESS_CONTROL_REQUEST_METHOD, "POST"))
                .andExpect(status().isForbidden());
    }

    @Test
    @DisplayName("한글·이모지 닉네임은 앞뒤 공백만 빼고 그대로 저장, 특수문자가 들어간 비밀번호로 로그인")
    void koreanNicknameAndSpecialPassword() throws Exception {
        // 20자 제한이라 키보드 특수문자 32개를 두 비밀번호로 나눠 확인. JSON 안의 \" 와 \\ 는 각각 " 와 \
        String[] passwords = {"A1 !\\\"#$%&'()*+,-./", "a:;<=>?@[\\\\]^_`{|}~"};
        String[] nicknames = {"  레몬🍋 테스트 ", "레몬🍋 둘째"};
        for (int i = 0; i < passwords.length; i++) {
            String username = "lemon0" + i;
            mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                            .content("{\"username\":\"" + username + "\",\"email\":\"" + username + "@test.com\",\"nickname\":\"" + nicknames[i] + "\","
                                    + "\"password\":\"" + passwords[i] + "\",\"passwordConfirm\":\"" + passwords[i] + "\"}"))
                    .andExpect(status().isCreated())
                    .andExpect(jsonPath("$.data.nickname").value(nicknames[i].strip()));

            String body = mockMvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                            .content("{\"username\":\"" + username + "\",\"password\":\"" + passwords[i] + "\"}"))
                    .andExpect(status().isOk())
                    .andReturn().getResponse().getContentAsString(java.nio.charset.StandardCharsets.UTF_8);
            assertThat((String) JsonPath.read(body, "$.data.nickname")).isEqualTo(nicknames[i].strip());
        }
    }

    @Test
    @DisplayName("아이디·이메일은 소문자로 통일: 대문자로 가입한 아이디도 소문자로 로그인, 대소문자만 다른 이메일은 중복")
    void caseInsensitiveUsernameAndEmail() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson(" Lemon01 ", "Lemon@Test.com", "레몬", "password123", "password123")))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.username").value("lemon01"));

        assertThat(loginAndGetToken("LEMON01", "password123")).isNotBlank();

        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon02", "LEMON@test.COM", "레몬2", "password123", "password123")))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.data.errors.email").value("이미 가입한 이메일입니다"));
    }

    @Test
    @DisplayName("한글 비밀번호는 가입 400, 72바이트 넘는 비밀번호로 로그인하면 500이 아니라 401")
    void nonAsciiPassword() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon01", "lemon@test.com", "레몬", "abc비밀번호123", "abc비밀번호123")))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.data.errors.password").value("비밀번호는 영문, 숫자, 특수문자만 쓸 수 있어요."));

        signup("lemon01", "lemon@test.com");
        mockMvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"lemon01\",\"password\":\"" + "한".repeat(64) + "\"}"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.code").value("LOGIN_FAILED"));
    }

    @Test
    @DisplayName("닉네임: 다듬은 뒤 1자·21자 이상이거나 줄바꿈이 있으면 400, 정확히 20자는 통과")
    void nicknameRules() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon01", "lemon@test.com", " 가 ", "password123", "password123")))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.data.errors.nickname").value("닉네임은 앞뒤 공백을 빼고 2자 이상 20자 이하로 입력하세요."));

        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon01", "lemon@test.com", "가".repeat(21), "password123", "password123")))
                .andExpect(status().isBadRequest());

        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon20", "lemon20@test.com", "  " + "가".repeat(20) + "  ", "password123", "password123")))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.nickname").value("가".repeat(20))); // 앞뒤 공백 빼고 정확히 20자는 통과

        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon01", "lemon@test.com", "줄\\n바꿈", "password123", "password123")))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.data.errors.nickname").value("닉네임에 줄바꿈이나 제어 문자는 쓸 수 없어요."));
    }

    @Test
    @DisplayName("JSON이 아닌 Content-Type: 500이 아니라 415")
    void unsupportedMediaType() throws Exception {
        mockMvc.perform(post("/api/auth/login").contentType(MediaType.TEXT_PLAIN).content("username=a"))
                .andExpect(status().isUnsupportedMediaType())
                .andExpect(jsonPath("$.success").value(false))
                .andExpect(jsonPath("$.code").value("UNSUPPORTED_MEDIA_TYPE"));
    }

    @Test
    @DisplayName("소문자 bearer도 받아들이고, 토큰은 맞는데 회원이 없어졌으면 401")
    void bearerCaseAndDeletedMember() throws Exception {
        signup("lemon01", "lemon@test.com");
        String token = loginAndGetToken("lemon01", "password123");

        mockMvc.perform(get("/api/members/me").header(HttpHeaders.AUTHORIZATION, "bearer " + token))
                .andExpect(status().isOk());

        memberRepository.deleteAll();
        mockMvc.perform(get("/api/members/me").header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.code").value("UNAUTHORIZED"));
    }

    @Test
    @DisplayName("아이디: 영문 소문자·숫자·_ 1~20자. 1자·_ 허용, 21자·하이픈은 400")
    void usernameRules() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("a", "a@test.com", "에이", "password123", "password123")))
                .andExpect(status().isCreated());
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon_01", "b@test.com", "비", "password123", null)))
                .andExpect(status().isBadRequest()); // 닉네임 1자
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon_01", "b@test.com", "언더바", "password123", "password123")))
                .andExpect(status().isCreated());
        for (String bad : new String[]{"a".repeat(21), "lemon-01", "레몬"}) {
            mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                            .content(signupJson(bad, "c@test.com", "씨씨", "password123", "password123")))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.data.errors.username").value("아이디는 영문 소문자, 숫자, _로 1자 이상 20자 이하로 입력하세요."));
        }
    }

    @Test
    @DisplayName("비밀번호: 8~20자, 영문과 숫자·특수문자 섞기")
    void passwordRules() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon01", "lemon@test.com", "레몬", "abcd1234abcd1234abcd", null)))
                .andExpect(status().isCreated()); // 정확히 20자
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon02", "lemon2@test.com", "레몬2", "abcd1234abcd1234abcd1", null)))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.data.errors.password").value("비밀번호는 8자 이상 20자 이하로 입력하세요."));
        for (String bad : new String[]{"abcdefgh", "12345678", "!@#$%^&*"}) {
            mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                            .content(signupJson("lemon02", "lemon2@test.com", "레몬2", bad, null)))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.data.errors.password").value("비밀번호는 영문과 함께 숫자나 특수문자를 1자 이상 넣어 주세요."));
        }
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon03", "lemon3@test.com", "레몬3", "password!", null)))
                .andExpect(status().isCreated()); // 영문 + 특수문자
    }

    @Test
    @DisplayName("닉네임 중복(대소문자 무시)은 가입 409")
    void duplicateNickname() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon01", "lemon@test.com", "Lemon", "password123", "password123")))
                .andExpect(status().isCreated());
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("lemon02", "lemon2@test.com", " lemon ", "password123", "password123")))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.code").value("DUPLICATE_NICKNAME"))
                .andExpect(jsonPath("$.data.errors.nickname").value("이미 사용 중인 닉네임입니다"));
    }

    @Test
    @DisplayName("아이디 찾기: 로그인 없이 이메일로 조회, 아이디·이메일은 일부 가려서 응답")
    void findId() throws Exception {
        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content(signupJson("student23", "student@example.com", "레몬", "password123", "password123")))
                .andExpect(status().isCreated());

        mockMvc.perform(post("/api/auth/find-id").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"email\":\"  Student@Example.com \"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.data.maskedUsername").value("st*****23"))
                .andExpect(jsonPath("$.data.maskedEmail").value("s***@example.com"))
                .andExpect(jsonPath("$.data.username").doesNotExist());
    }

    @Test
    @DisplayName("아이디 찾기: 없는 이메일 404, 형식 오류 400")
    void findIdErrors() throws Exception {
        mockMvc.perform(post("/api/auth/find-id").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"email\":\"nobody@example.com\"}"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.code").value("ACCOUNT_NOT_FOUND"))
                .andExpect(jsonPath("$.message").value("입력한 이메일로 가입한 계정이 없어요. 이메일을 다시 확인해 주세요."));

        mockMvc.perform(post("/api/auth/find-id").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"email\":\"not-email\"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.data.errors.email").value("이메일 형식이 아닙니다."));
    }

    @Test
    @DisplayName("잘못된 JSON 본문: 400 INVALID_INPUT")
    void malformedJson() throws Exception {
        mockMvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON).content("{oops"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value("INVALID_INPUT"));
    }
}
