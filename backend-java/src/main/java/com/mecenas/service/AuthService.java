package com.mecenas.service;

import com.mecenas.common.ApiException;
import com.mecenas.common.RateLimiter;
import com.mecenas.domain.AuthActionToken;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.repository.AuthActionTokenRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.security.AuthenticatedUser;
import com.mecenas.security.JwtService;
import com.mecenas.web.dto.RegisterRequest;
import com.mecenas.web.dto.TokenResponse;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.time.Duration;
import java.time.Instant;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte das rotas de autenticacao email/senha de routes/auth.py. */
@Service
@Transactional
public class AuthService {

    private static final Logger log = LoggerFactory.getLogger(AuthService.class);

    /** Validade dos links enviados por e-mail. */
    private static final Duration VERIFY_TTL = Duration.ofDays(3);
    private static final Duration RESET_TTL = Duration.ofHours(1);

    private static final SecureRandom RANDOM = new SecureRandom();

    private final UserRepository userRepository;
    private final AuthActionTokenRepository tokenRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;
    private final ReferralService referralService;
    private final EmailService emailService;
    private final RateLimiter rateLimiter;
    private final String appBaseUrl;

    public AuthService(UserRepository userRepository, AuthActionTokenRepository tokenRepository,
                       PasswordEncoder passwordEncoder, JwtService jwtService,
                       ReferralService referralService, EmailService emailService,
                       RateLimiter rateLimiter,
                       @Value("${mecenas.app-base-url}") String appBaseUrl) {
        this.userRepository = userRepository;
        this.tokenRepository = tokenRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
        this.referralService = referralService;
        this.emailService = emailService;
        this.rateLimiter = rateLimiter;
        this.appBaseUrl = appBaseUrl;
    }

    public TokenResponse register(RegisterRequest request, String clientIp) {
        rateLimiter.check("register-ip:" + clientIp, 5, Duration.ofHours(1));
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
        if (request.termsAccepted() == null || !request.termsAccepted()) {
            throw ApiException.badRequest(
                    "É preciso aceitar os termos de uso e a política de privacidade");
        }

        User user = new User();
        user.email = request.email();
        user.passwordHash = passwordEncoder.encode(request.password());
        user.roles = List.of(role);
        user.termsAccepted = true;
        user.termsAcceptedAt = Instant.now();
        user.privacyAccepted = true;
        user.privacyAcceptedAt = Instant.now();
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
        sendVerificationEmail(user);
        return issueTokens(user);
    }

    public TokenResponse login(String email, String password, String clientIp) {
        // Freio de força bruta: por conta (protege o alvo) e por IP (protege o parque).
        rateLimiter.check("login:" + email.toLowerCase(), 8, Duration.ofMinutes(10));
        rateLimiter.check("login-ip:" + clientIp, 30, Duration.ofMinutes(15));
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

    // ===== Verificação de e-mail =====

    public Map<String, Object> verifyEmail(String rawToken) {
        AuthActionToken token = consumeValidToken(rawToken, AuthActionToken.EMAIL_VERIFY,
                "Link de verificação inválido ou expirado");
        User user = userRepository.findById(token.userId)
                .orElseThrow(() -> ApiException.notFound("Usuário não encontrado"));
        if (!user.emailVerified) {
            user.emailVerified = true;
            userRepository.save(user);
            log.info("E-mail verificado id={} email={}", user.id, user.email);
        }
        return Map.of("ok", true, "detail", "E-mail confirmado com sucesso");
    }

    public Map<String, Object> resendVerification(String email) {
        rateLimiter.check("resend-verify:" + email.toLowerCase(), 3, Duration.ofMinutes(15));
        User user = userRepository.findByEmail(email)
                .orElseThrow(() -> ApiException.notFound("Usuário não encontrado"));
        if (user.emailVerified) {
            throw ApiException.badRequest("Este e-mail já está confirmado");
        }
        sendVerificationEmail(user);
        return Map.of("ok", true, "detail", "E-mail de confirmação reenviado");
    }

    // ===== Redefinição de senha =====

    public Map<String, Object> forgotPassword(String email, String clientIp) {
        rateLimiter.check("forgot-ip:" + clientIp, 10, Duration.ofHours(1));
        rateLimiter.check("forgot:" + email.toLowerCase(), 3, Duration.ofMinutes(15));
        userRepository.findByEmail(email).ifPresentOrElse(user -> {
            String raw = issueToken(user, AuthActionToken.PASSWORD_RESET, RESET_TTL);
            String link = appBaseUrl + "/redefinir-senha?token=" + raw;
            emailService.sendPasswordReset(user.email, user.displayName(), link);
            log.info("Reset de senha solicitado id={} email={}", user.id, user.email);
        }, () -> log.info("Reset de senha solicitado para e-mail não cadastrado ({})", email));
        // Resposta idêntica com ou sem cadastro: não revela quais e-mails existem.
        return Map.of("ok", true,
                "detail", "Se o e-mail estiver cadastrado, enviamos as instruções de redefinição");
    }

    public Map<String, Object> resetPassword(String rawToken, String newPassword) {
        if (newPassword == null || newPassword.length() < 6) {
            throw ApiException.badRequest("A senha deve ter pelo menos 6 caracteres");
        }
        AuthActionToken token = consumeValidToken(rawToken, AuthActionToken.PASSWORD_RESET,
                "Link de redefinição inválido ou expirado");
        User user = userRepository.findById(token.userId)
                .orElseThrow(() -> ApiException.notFound("Usuário não encontrado"));
        user.passwordHash = passwordEncoder.encode(newPassword);
        // Usar o link provou a posse da caixa de e-mail — vale como verificação.
        user.emailVerified = true;
        userRepository.save(user);
        log.info("Senha redefinida id={} email={}", user.id, user.email);
        return Map.of("ok", true, "detail", "Senha redefinida com sucesso. Faça login com a nova senha");
    }

    // ===== Internos =====

    private void sendVerificationEmail(User user) {
        String raw = issueToken(user, AuthActionToken.EMAIL_VERIFY, VERIFY_TTL);
        String link = appBaseUrl + "/verificar-email?token=" + raw;
        emailService.sendEmailVerification(user.email, user.displayName(), link);
    }

    /** Invalida os links anteriores do mesmo tipo e emite um novo token. */
    private String issueToken(User user, String type, Duration ttl) {
        tokenRepository.invalidateAllForUser(user.id, type, Instant.now());
        byte[] bytes = new byte[32];
        RANDOM.nextBytes(bytes);
        String raw = HexFormat.of().formatHex(bytes);
        AuthActionToken token = new AuthActionToken();
        token.userId = user.id;
        token.tokenHash = sha256Hex(raw);
        token.type = type;
        token.expiresAt = Instant.now().plus(ttl);
        tokenRepository.save(token);
        return raw;
    }

    /** Valida e queima o token (uso único, atômico sob concorrência). */
    private AuthActionToken consumeValidToken(String rawToken, String type, String errorDetail) {
        if (rawToken == null || rawToken.isBlank()) {
            throw ApiException.badRequest(errorDetail);
        }
        String hash = sha256Hex(rawToken);
        // UPDATE condicional: dois requests com o mesmo token disputam a linha e
        // só um consegue marcar usedAt — o outro recebe 0 linhas afetadas.
        if (tokenRepository.consumeIfValid(hash, type, Instant.now()) != 1) {
            throw ApiException.badRequest(errorDetail);
        }
        return tokenRepository.findByTokenHashAndType(hash, type)
                .orElseThrow(() -> ApiException.badRequest(errorDetail));
    }

    private static String sha256Hex(String value) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(digest.digest(value.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256 indisponível", e);
        }
    }

    private TokenResponse issueTokens(User user) {
        List<String> roles = user.roles.stream().map(Enum::name).toList();
        return TokenResponse.of(
                jwtService.createAccessToken(user.email, roles),
                jwtService.createRefreshToken(user.email));
    }
}
