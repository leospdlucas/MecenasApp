package com.mecenas;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.support.AbstractIntegrationTest;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;

/** LGPD (exportar/excluir conta) e o gate de e-mail verificado. */
class AccountTests extends AbstractIntegrationTest {

    @Test
    void exportacaoDeDadosTrazUsuario() throws Exception {
        User u = createUser("export@teste.dev", "senha123", Role.READER);
        mvc.perform(get("/users/me/export").header("Authorization", bearer(u)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.usuario.email").value("export@teste.dev"))
                .andExpect(jsonPath("$.doacoes").isArray());
    }

    @Test
    void exclusaoComSenhaErradaFalha() throws Exception {
        User u = createUser("del1@teste.dev", "senha123", Role.READER);
        mvc.perform(delete("/users/me").header("Authorization", bearer(u))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(json.writeValueAsString(Map.of("password", "errada"))))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void exclusaoAnonimizaOTitular() throws Exception {
        User u = createUser("del2@teste.dev", "senha123", Role.READER);
        mvc.perform(delete("/users/me").header("Authorization", bearer(u))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(json.writeValueAsString(Map.of("password", "senha123"))))
                .andExpect(status().isOk());

        User depois = userRepository.findById(u.id).orElseThrow();
        org.assertj.core.api.Assertions.assertThat(depois.email).startsWith("excluido-");
        org.assertj.core.api.Assertions.assertThat(depois.passwordHash).isNull();
        org.assertj.core.api.Assertions.assertThat(depois.accountStatus).isEqualTo("deleted");
    }

    @Test
    void autorSemEmailVerificadoNaoCriaObra() throws Exception {
        User autor = createUser("naoverif@teste.dev", "senha123", Role.AUTHOR);
        autor.emailVerified = false;
        userRepository.save(autor);

        String body = json.writeValueAsString(Map.of(
                "titulo", "Minha Obra", "categoria", "LITERATURA", "descricao", "desc"));
        mvc.perform(post("/works").header("Authorization", bearer(autor))
                        .contentType(MediaType.APPLICATION_JSON).content(body))
                .andExpect(status().isForbidden());
    }
}
