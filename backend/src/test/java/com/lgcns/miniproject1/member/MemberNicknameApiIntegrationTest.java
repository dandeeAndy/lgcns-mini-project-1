package com.lgcns.miniproject1.member;

import com.lgcns.miniproject1.security.JwtTokenProvider;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** 마이페이지: 내 정보 확인과 닉네임 수정 (PATCH /api/members/me/nickname) */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:mypagetest;MODE=MariaDB;DB_CLOSE_DELAY=-1",
        "spring.datasource.driver-class-name=org.h2.Driver",
        "spring.datasource.username=sa",
        "spring.datasource.password=",
        "spring.jpa.hibernate.ddl-auto=create-drop",
        "jwt.secret=test-only-secret-key-for-junit-0123456789abcdef",
        "app.cors.allowed-origins=http://localhost:3000"
})
@AutoConfigureMockMvc
class MemberNicknameApiIntegrationTest {

    @Autowired
    MockMvc mockMvc;

    @Autowired
    MemberRepository memberRepository;

    @Autowired
    JwtTokenProvider jwtTokenProvider;

    Member me;
    Member other;

    @BeforeEach
    void setUp() {
        memberRepository.deleteAll();
        me = memberRepository.save(Member.builder().username("study01").email("study@example.com")
                .password("$2a$10$hash").nickname("열공러").build());
        other = memberRepository.save(Member.builder().username("study02").email("other@example.com")
                .password("$2a$10$hash").nickname("공부왕").build());
    }

    private String bearer(Member member) {
        return "Bearer " + jwtTokenProvider.createToken(member.getId(), member.getUsername(), Role.ROLE_USER);
    }

    private ResultActions change(Member member, String json) throws Exception {
        return mockMvc.perform(patch("/api/members/me/nickname").header(HttpHeaders.AUTHORIZATION, bearer(member))
                .contentType(MediaType.APPLICATION_JSON).content(json));
    }

    @Test
    @DisplayName("닉네임 수정: 앞뒤 공백을 빼고 저장하고, 바뀐 내 정보(아이디·이메일·닉네임)를 돌려준다. 내 정보 조회에도 반영")
    void changeNickname() throws Exception {
        change(me, "{\"nickname\":\"  새닉네임 🍋  \"}")
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.data.id").value(me.getId()))
                .andExpect(jsonPath("$.data.username").value("study01"))
                .andExpect(jsonPath("$.data.email").value("study@example.com"))
                .andExpect(jsonPath("$.data.nickname").value("새닉네임 🍋"));

        mockMvc.perform(get("/api/members/me").header(HttpHeaders.AUTHORIZATION, bearer(me)))
                .andExpect(jsonPath("$.data.nickname").value("새닉네임 🍋"));
        assertThat(memberRepository.findById(me.getId()).orElseThrow().getNickname()).isEqualTo("새닉네임 🍋");
        // 남의 닉네임은 그대로
        assertThat(memberRepository.findById(other.getId()).orElseThrow().getNickname()).isEqualTo("공부왕");
    }

    @Test
    @DisplayName("다른 회원이 쓰는 닉네임(대소문자 무시)이면 409, 바뀌지 않음")
    void duplicate() throws Exception {
        change(me, "{\"nickname\":\"공부왕\"}")
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.code").value("DUPLICATE_NICKNAME"))
                .andExpect(jsonPath("$.data.errors.nickname").value("이미 사용 중인 닉네임입니다"));

        change(other, "{\"nickname\":\"Lemon\"}").andExpect(status().isOk());
        change(me, "{\"nickname\":\"LEMON\"}").andExpect(status().isConflict());
        assertThat(memberRepository.findById(me.getId()).orElseThrow().getNickname()).isEqualTo("열공러");
    }

    @Test
    @DisplayName("내 지금 닉네임과 같은 값(대소문자만 바꾼 값 포함)은 중복이 아니다")
    void sameAsMine() throws Exception {
        change(me, "{\"nickname\":\"열공러\"}").andExpect(status().isOk())
                .andExpect(jsonPath("$.data.nickname").value("열공러"));
        change(me, "{\"nickname\":\"Yeol\"}").andExpect(status().isOk());
        change(me, "{\"nickname\":\"yeol\"}").andExpect(status().isOk())
                .andExpect(jsonPath("$.data.nickname").value("yeol"));
    }

    @Test
    @DisplayName("규칙 위반(빈칸·공백만·1자·21자·줄바꿈·칸 없음·JSON 아님)은 400, 정확히 20자는 통과")
    void invalid() throws Exception {
        for (String json : List.of("{\"nickname\":\"\"}", "{\"nickname\":\"   \"}", "{\"nickname\":\" 가 \"}",
                "{\"nickname\":\"" + "가".repeat(21) + "\"}", "{\"nickname\":\"줄\\n바꿈\"}", "{}")) {
            change(me, json)
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.code").value("INVALID_INPUT"))
                    .andExpect(jsonPath("$.data.errors.nickname").exists());
        }
        change(me, "{\"nickname\":\" 가 \"}")
                .andExpect(jsonPath("$.data.errors.nickname").value("닉네임은 앞뒤 공백을 빼고 2자 이상 20자 이하로 입력하세요."));
        change(me, "not json").andExpect(status().isBadRequest());
        assertThat(memberRepository.findById(me.getId()).orElseThrow().getNickname()).isEqualTo("열공러");

        change(me, "{\"nickname\":\"" + "가".repeat(20) + "\"}").andExpect(status().isOk());
    }

    @Test
    @DisplayName("토큰 없음·위조 토큰은 401, PUT·POST 등 다른 메서드는 405")
    void unauthorized() throws Exception {
        mockMvc.perform(patch("/api/members/me/nickname").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"nickname\":\"새이름\"}"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(patch("/api/members/me/nickname").header(HttpHeaders.AUTHORIZATION, "Bearer forged.token.value")
                        .contentType(MediaType.APPLICATION_JSON).content("{\"nickname\":\"새이름\"}"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(post("/api/members/me/nickname").header(HttpHeaders.AUTHORIZATION, bearer(me))
                        .contentType(MediaType.APPLICATION_JSON).content("{\"nickname\":\"새이름\"}"))
                .andExpect(status().isMethodNotAllowed());
        assertThat(memberRepository.findById(me.getId()).orElseThrow().getNickname()).isEqualTo("열공러");
    }
}
