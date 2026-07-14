package com.mecenas.support;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.mecenas.common.RateLimiter;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.repository.UserRepository;
import com.mecenas.security.JwtService;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.web.servlet.MockMvc;

/**
 * Base dos testes de integração: sobe o contexto completo com MockMvc e H2,
 * e oferece atalhos para criar usuários e emitir tokens. Limpa o rate limiter
 * antes de cada teste (bean singleton — contadores vazariam entre casos).
 */
@SpringBootTest
@AutoConfigureMockMvc
public abstract class AbstractIntegrationTest {

    @Autowired protected MockMvc mvc;
    @Autowired protected ObjectMapper json;
    @Autowired protected UserRepository userRepository;
    @Autowired protected PasswordEncoder passwordEncoder;
    @Autowired protected JwtService jwtService;
    @Autowired protected RateLimiter rateLimiter;

    @BeforeEach
    void resetRateLimiter() {
        rateLimiter.reset();
    }

    /** Cria um usuário direto no banco (e-mail verificado, KYC aprovado). */
    protected User createUser(String email, String password, Role... roles) {
        User u = new User();
        u.email = email;
        u.passwordHash = passwordEncoder.encode(password);
        u.name = email.split("@")[0];
        u.roles = new java.util.ArrayList<>(List.of(roles));
        u.emailVerified = true;
        u.kycStatus = "approved";
        u.termsAccepted = true;
        u.privacyAccepted = true;
        return userRepository.save(u);
    }

    /** Token de acesso "Bearer ..." para o usuário. */
    protected String bearer(User user) {
        List<String> roles = user.roles.stream().map(Enum::name).toList();
        return "Bearer " + jwtService.createAccessToken(user.email, roles);
    }
}
