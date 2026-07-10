package com.mecenas.service;

import com.mecenas.common.ApiException;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.repository.UserRepository;
import com.mecenas.security.AuthenticatedUser;
import com.mecenas.security.JwtService;
import com.mecenas.web.dto.RegisterRequest;
import com.mecenas.web.dto.TokenResponse;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte das rotas de autenticacao email/senha de routes/auth.py. */
@Service
@Transactional
public class AuthService {

    private static final Logger log = LoggerFactory.getLogger(AuthService.class);

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;
    private final ReferralService referralService;
    private final EmailService emailService;

    public AuthService(UserRepository userRepository, PasswordEncoder passwordEncoder,
                       JwtService jwtService, ReferralService referralService,
                       EmailService emailService) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
        this.referralService = referralService;
        this.emailService = emailService;
    }

    public TokenResponse register(RegisterRequest request) {
        if (userRepository.findByEmail(request.email()).isPresent()) {
            throw ApiException.badRequest("E-mail já cadastrado");
        }
        Role role;
        try {
            role = Role.valueOf(request.role());
        } catch (IllegalArgumentException e) {
            throw ApiException.badRequest("Papel inválido: " + request.role());
        }
        // ADMIN nunca é auto-atribuído no cadastro; só outro admin concede
        // (via /users/promote). Sem esta trava, qualquer um viraria admin.
        if (role == Role.ADMIN) {
            throw ApiException.forbidden("Não é possível registrar como ADMIN");
        }

        User user = new User();
        user.email = request.email();
        user.passwordHash = passwordEncoder.encode(request.password());
        user.roles = List.of(role);
        userRepository.save(user);
        log.info("Usuário registrado id={} email={} papel={}", user.id, user.email, role);

        if (request.referralCode() != null && !request.referralCode().isBlank()) {
            try {
                referralService.registerReferralOnSignup(user.id, request.referralCode(),
                        request.sourceHandle());
            } catch (Exception e) {
                log.warn("Falha ao registrar referral: {}", e.getMessage());
            }
        }
        emailService.sendWelcomeEmail(user.email, user.displayName());
        return issueTokens(user);
    }

    public TokenResponse login(String email, String password) {
        User user = userRepository.findByEmail(email).orElse(null);
        // Mesma mensagem para "e-mail não existe" e "senha errada" (não vaza se o
        // e-mail está cadastrado). O log distingue os casos para a sustentação.
        if (user == null) {
            log.warn("Login falhou: e-mail não cadastrado ({})", email);
            throw ApiException.unauthorized("E-mail ou senha incorretos");
        }
        if (user.passwordHash == null || !passwordEncoder.matches(password, user.passwordHash)) {
            log.warn("Login falhou: senha incorreta para email={} (id={})", email, user.id);
            throw ApiException.unauthorized("E-mail ou senha incorretos");
        }
        log.info("Login OK email={} id={}", email, user.id);
        return issueTokens(user);
    }

    public TokenResponse refresh(String refreshToken) {
        try {
            AuthenticatedUser tokenData = jwtService.decodeToken(refreshToken, "refresh");
            User user = userRepository.findByEmail(tokenData.email())
                    .orElseThrow(() -> ApiException.unauthorized("Usuário não encontrado"));
            return issueTokens(user);
        } catch (ApiException e) {
            throw ApiException.unauthorized("Token de atualização inválido");
        }
    }

    public User me(String email) {
        return userRepository.findByEmail(email)
                .orElseThrow(() -> ApiException.notFound("Usuário não encontrado"));
    }

    private TokenResponse issueTokens(User user) {
        List<String> roles = user.roles.stream().map(Enum::name).toList();
        return TokenResponse.of(
                jwtService.createAccessToken(user.email, roles),
                jwtService.createRefreshToken(user.email));
    }
}
