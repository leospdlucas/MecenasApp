package com.mecenas;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.mecenas.domain.Role;
import com.mecenas.support.AbstractIntegrationTest;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;

/** Contrato de autenticação: cadastro, aceite de termos, login e /auth/me. */
class AuthFlowTests extends AbstractIntegrationTest {

    private String registerBody(String email, boolean terms) throws Exception {
        return json.writeValueAsString(Map.of(
                "email", email, "password", "senha123", "role", "READER",
                "terms_accepted", terms));
    }

    @Test
    void cadastroComAceiteDevolveToken() throws Exception {
        mvc.perform(post("/auth/register").contentType(MediaType.APPLICATION_JSON)
                        .content(registerBody("novo@teste.dev", true)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.access_token").exists())
                .andExpect(jsonPath("$.refresh_token").exists());
    }

    @Test
    void cadastroSemAceitarTermosEhRejeitado() throws Exception {
        mvc.perform(post("/auth/register").contentType(MediaType.APPLICATION_JSON)
                        .content(registerBody("semtermos@teste.dev", false)))
                .andExpect(status().isBadRequest());
    }

    @Test
    void naoPermiteCadastroComoAdmin() throws Exception {
        String body = json.writeValueAsString(Map.of(
                "email", "admin@teste.dev", "password", "senha123",
                "role", "ADMIN", "terms_accepted", true));
        mvc.perform(post("/auth/register").contentType(MediaType.APPLICATION_JSON).content(body))
                .andExpect(status().isForbidden());
    }

    @Test
    void loginComSenhaErradaRetorna401() throws Exception {
        createUser("login@teste.dev", "senha123", Role.READER);
        mvc.perform(post("/auth/login")
                        .contentType(MediaType.APPLICATION_FORM_URLENCODED)
                        .param("username", "login@teste.dev").param("password", "errada"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void loginCorretoDaAcessoAoMe() throws Exception {
        createUser("me@teste.dev", "senha123", Role.READER);
        String token = mvc.perform(post("/auth/login")
                        .contentType(MediaType.APPLICATION_FORM_URLENCODED)
                        .param("username", "me@teste.dev").param("password", "senha123"))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        String access = json.readTree(token).get("access_token").asText();

        mvc.perform(get("/auth/me").header("Authorization", "Bearer " + access))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.email").value("me@teste.dev"));
    }
}
