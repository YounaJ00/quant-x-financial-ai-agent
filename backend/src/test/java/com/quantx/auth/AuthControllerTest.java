package com.quantx.auth;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.jayway.jsonpath.JsonPath;
import io.jsonwebtoken.Claims;
import java.util.List;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;

// seed.sql로 넣은 analyst_001(비밀번호 password)을 쓴다.
@SpringBootTest
@AutoConfigureMockMvc
class AuthControllerTest {

    @Autowired
    MockMvc mockMvc;

    @Autowired
    JwtProvider jwtProvider;

    @Test
    @DisplayName("로그인하면 role과 scopes가 담긴 토큰을 준다")
    void loginReturnsTokenWithRoleAndScopes() throws Exception {
        MvcResult result = mockMvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"userId\":\"analyst_001\",\"password\":\"password\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true))
                .andReturn();

        String token = JsonPath.read(
                result.getResponse().getContentAsString(), "$.data.accessToken");
        Claims claims = jwtProvider.parse(token);

        assertThat(claims.getSubject()).isEqualTo("analyst_001");
        assertThat(claims.get("role", String.class)).isEqualTo("JUNIOR_ANALYST");
        assertThat(claims.get("scopes", List.class))
                .containsExactlyInAnyOrder("RAG_READ", "MARKET_DATA_READ", "REPORT_READ");
    }

    @Test
    @DisplayName("틀린 비밀번호와 없는 아이디는 같은 401 응답을 받는다")
    void wrongPasswordAndUnknownUserGetSameResponse() throws Exception {
        String wrongPasswordMessage = loginFailureMessage("analyst_001", "wrong-password");
        String unknownUserMessage = loginFailureMessage("nobody", "password");

        assertThat(wrongPasswordMessage).isEqualTo(unknownUserMessage);
    }

    @Test
    @DisplayName("토큰 없이 보호된 경로를 부르면 403이 아니라 401을 받는다")
    void protectedPathWithoutTokenReturns401() throws Exception {
        mockMvc.perform(get("/api/research-requests"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.error.code").value("UNAUTHORIZED"));
    }

    @Test
    @DisplayName("검증 실패 응답에 입력한 비밀번호를 싣지 않는다")
    void validationErrorDoesNotEchoPassword() throws Exception {
        MvcResult result = mockMvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"userId\":\"\",\"password\":\"secret-typed-by-user\"}"))
                .andExpect(status().isBadRequest())
                .andReturn();

        assertThat(result.getResponse().getContentAsString()).doesNotContain("secret-typed-by-user");
    }

    private String loginFailureMessage(String userId, String password) throws Exception {
        MvcResult result = mockMvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"userId\":\"" + userId + "\",\"password\":\"" + password + "\"}"))
                .andExpect(status().isUnauthorized())
                .andReturn();
        return JsonPath.read(result.getResponse().getContentAsString(), "$.error.message");
    }
}
