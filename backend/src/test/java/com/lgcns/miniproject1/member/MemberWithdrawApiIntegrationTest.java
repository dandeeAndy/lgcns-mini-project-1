package com.lgcns.miniproject1.member;

import com.lgcns.miniproject1.aiclient.AiClient;
import com.lgcns.miniproject1.category.Category;
import com.lgcns.miniproject1.category.CategoryRepository;
import com.lgcns.miniproject1.chat.ChatMessage;
import com.lgcns.miniproject1.chat.ChatMessageRepository;
import com.lgcns.miniproject1.chat.ChatRole;
import com.lgcns.miniproject1.chat.ChatRoom;
import com.lgcns.miniproject1.chat.ChatRoomRepository;
import com.lgcns.miniproject1.security.JwtTokenProvider;
import com.lgcns.miniproject1.til.entity.TilPost;
import com.lgcns.miniproject1.til.repository.TilPostRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;
import org.springframework.web.client.ResourceAccessException;

import java.time.LocalDate;
import java.time.LocalDateTime;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.BDDMockito.willThrow;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * 회원 탈퇴 (POST /api/members/me/withdraw).
 * 비밀번호 확인, 내 데이터(TIL·대화방·대화·보안키·AI 색인)만 지워지는지, 다른 회원 데이터는 그대로인지 본다.
 * AI 서비스는 @MockitoBean 가짜로 넣고 색인 삭제 요청이 갔는지만 확인한다(테스트에서 AI 서비스를 부르지 않는다).
 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:withdrawtest;MODE=MariaDB;DB_CLOSE_DELAY=-1",
        "spring.datasource.driver-class-name=org.h2.Driver",
        "spring.datasource.username=sa",
        "spring.datasource.password=",
        "spring.jpa.hibernate.ddl-auto=create-drop",
        "jwt.secret=test-only-secret-key-for-junit-0123456789abcdef",
        "app.cors.allowed-origins=http://localhost:3000"
})
@AutoConfigureMockMvc
class MemberWithdrawApiIntegrationTest {

    @Autowired MockMvc mockMvc;
    @Autowired MemberRepository memberRepository;
    @Autowired CategoryRepository categoryRepository;
    @Autowired TilPostRepository tilPostRepository;
    @Autowired ChatRoomRepository chatRoomRepository;
    @Autowired ChatMessageRepository chatMessageRepository;
    @Autowired PasswordResetKeyRepository passwordResetKeyRepository;
    @Autowired JwtTokenProvider jwtTokenProvider;
    @Autowired PasswordEncoder passwordEncoder;

    @MockitoBean AiClient aiClient;

    Member me;
    Member other;
    Long myTil1;
    Long myTil2;
    Long otherTil;

    @BeforeEach
    void setUp() {
        chatMessageRepository.deleteAll();
        chatRoomRepository.deleteAll();
        passwordResetKeyRepository.deleteAll();
        tilPostRepository.deleteAll();
        memberRepository.deleteAll();

        String hash = passwordEncoder.encode("mypass123");
        me = memberRepository.save(Member.builder().username("leaver01").email("leaver@test.com")
                .password(hash).nickname("떠나는사람").build());
        other = memberRepository.save(Member.builder().username("stayer01").email("stayer@test.com")
                .password(hash).nickname("남는사람").build());

        Category category = categoryRepository.findAll().stream().findFirst()
                .orElseGet(() -> categoryRepository.save(new Category("Java", 1)));
        myTil1 = saveTil(me, category, "내 글 1");
        myTil2 = saveTil(me, category, "내 글 2");
        otherTil = saveTil(other, category, "남의 글");

        saveChat(me, "내 질문");
        saveChat(other, "남의 질문");

        passwordResetKeyRepository.save(new PasswordResetKey(me, "hash-me",
                LocalDateTime.now().plusMinutes(10)));
        passwordResetKeyRepository.save(new PasswordResetKey(other, "hash-other",
                LocalDateTime.now().plusMinutes(10)));
    }

    private Long saveTil(Member member, Category category, String title) {
        return tilPostRepository.save(TilPost.builder().member(member).category(category).title(title)
                .content("본문").studyDate(LocalDate.of(2026, 12, 18)).build()).getId();
    }

    private void saveChat(Member member, String question) {
        ChatRoom room = chatRoomRepository.save(new ChatRoom(member, question));
        chatMessageRepository.save(ChatMessage.builder().member(member).room(room)
                .role(ChatRole.USER).content(question).build());
        chatMessageRepository.save(ChatMessage.builder().member(member).room(room)
                .role(ChatRole.ASSISTANT).content("답").sources("[]").build());
    }

    private String bearer(Member member) {
        return "Bearer " + jwtTokenProvider.createToken(member.getId(), member.getUsername(), Role.ROLE_USER);
    }

    private ResultActions withdraw(Member member, String json) throws Exception {
        return mockMvc.perform(post("/api/members/me/withdraw").header(HttpHeaders.AUTHORIZATION, bearer(member))
                .contentType(MediaType.APPLICATION_JSON).content(json));
    }

    @Test
    @DisplayName("탈퇴: 204. 내 회원·TIL·대화방·대화·보안키가 지워지고, 내 글마다 AI 색인 삭제를 요청한다. 다른 회원 데이터는 그대로")
    void withdrawDeletesOnlyMyData() throws Exception {
        withdraw(me, "{\"password\":\"mypass123\"}").andExpect(status().isNoContent());

        assertThat(memberRepository.findById(me.getId())).isEmpty();
        assertThat(tilPostRepository.findAll()).extracting(TilPost::getId).containsExactly(otherTil);
        assertThat(chatRoomRepository.findAll()).extracting(room -> room.getMember().getId())
                .containsOnly(other.getId());
        assertThat(chatMessageRepository.findAll()).hasSize(2)
                .allMatch(message -> message.getMember().getId().equals(other.getId()));
        assertThat(passwordResetKeyRepository.findAll()).extracting(PasswordResetKey::getKeyHash)
                .containsExactly("hash-other");

        verify(aiClient).deleteIndex(myTil1);
        verify(aiClient).deleteIndex(myTil2);
        verify(aiClient, never()).deleteIndex(otherTil);

        // 남은 회원은 그대로 로그인 상태를 쓴다
        mockMvc.perform(get("/api/members/me").header(HttpHeaders.AUTHORIZATION, bearer(other)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.username").value("stayer01"));
    }

    @Test
    @DisplayName("탈퇴한 뒤 같은 토큰으로 내 정보·탈퇴를 다시 부르면 401 (다시 로그인)")
    void tokenOfWithdrawnMember() throws Exception {
        withdraw(me, "{\"password\":\"mypass123\"}").andExpect(status().isNoContent());

        mockMvc.perform(get("/api/members/me").header(HttpHeaders.AUTHORIZATION, bearer(me)))
                .andExpect(status().isUnauthorized());
        withdraw(me, "{\"password\":\"mypass123\"}").andExpect(status().isUnauthorized());
    }

    @Test
    @DisplayName("비밀번호가 틀리면 400 WRONG_PASSWORD(password 칸)이고 아무것도 지우지 않는다")
    void wrongPassword() throws Exception {
        withdraw(me, "{\"password\":\"wrongpass1\"}")
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.success").value(false))
                .andExpect(jsonPath("$.code").value("WRONG_PASSWORD"))
                .andExpect(jsonPath("$.data.errors.password").value("비밀번호가 맞지 않습니다."));

        assertThat(memberRepository.findById(me.getId())).isPresent();
        assertThat(tilPostRepository.findAll()).hasSize(3);
        assertThat(chatRoomRepository.findAll()).hasSize(2);
        verify(aiClient, never()).deleteIndex(anyLong());
    }

    @Test
    @DisplayName("비밀번호를 비우면 400 INVALID_INPUT, 토큰 없이 부르면 401")
    void invalidRequests() throws Exception {
        withdraw(me, "{\"password\":\"  \"}")
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value("INVALID_INPUT"))
                .andExpect(jsonPath("$.data.errors.password").exists());

        mockMvc.perform(post("/api/members/me/withdraw").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"password\":\"mypass123\"}"))
                .andExpect(status().isUnauthorized());
        assertThat(memberRepository.findById(me.getId())).isPresent();
    }

    @Test
    @DisplayName("AI 서비스가 꺼져 색인 삭제가 실패해도 탈퇴는 그대로 끝난다(204, 데이터 삭제 유지)")
    void withdrawEvenIfAiIsDown() throws Exception {
        willThrow(new ResourceAccessException("AI 서비스 연결 실패")).given(aiClient).deleteIndex(anyLong());

        withdraw(me, "{\"password\":\"mypass123\"}").andExpect(status().isNoContent());

        assertThat(memberRepository.findById(me.getId())).isEmpty();
        assertThat(tilPostRepository.findAll()).extracting(TilPost::getId).containsExactly(otherTil);
        verify(aiClient).deleteIndex(myTil1);
        verify(aiClient).deleteIndex(myTil2);
    }

    @Test
    @DisplayName("탈퇴한 아이디·이메일·닉네임으로 다시 가입할 수 있고, 새 계정에는 예전 데이터가 없다")
    void signupAgainAfterWithdraw() throws Exception {
        withdraw(me, "{\"password\":\"mypass123\"}").andExpect(status().isNoContent());

        mockMvc.perform(post("/api/auth/signup").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"leaver01\",\"email\":\"leaver@test.com\","
                                + "\"nickname\":\"떠나는사람\",\"password\":\"newpass123\"}"))
                .andExpect(status().isCreated());

        Member again = memberRepository.findAll().stream()
                .filter(member -> member.getUsername().equals("leaver01")).findFirst().orElseThrow();
        assertThat(again.getId()).isNotEqualTo(me.getId());
        assertThat(tilPostRepository.findAll()).extracting(TilPost::getId).containsExactly(otherTil);
        assertThat(chatRoomRepository.findAll()).extracting(room -> room.getMember().getId())
                .containsOnly(other.getId());
    }
}
