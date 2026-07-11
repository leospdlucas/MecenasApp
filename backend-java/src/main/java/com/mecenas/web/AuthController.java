package com.mecenas.web;

import com.mecenas.domain.User;
import com.mecenas.security.CurrentUserService;
import com.mecenas.service.AuthService;
import com.mecenas.web.dto.ForgotPasswordRequest;
import com.mecenas.web.dto.RegisterRequest;
import com.mecenas.web.dto.ResetPasswordRequest;
import com.mecenas.web.dto.TokenResponse;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/auth")
public class AuthController {

    private final AuthService authService;
    private final CurrentUserService currentUser;

    public AuthController(AuthService authService, CurrentUserService currentUser) {
        this.authService = authService;
        this.currentUser = currentUser;
    }

    @PostMapping("/register")
    public TokenResponse register(@Valid @RequestBody RegisterRequest request,
                                  HttpServletRequest http) {
        return authService.register(request, http.getRemoteAddr());
    }

    /** Login OAuth2 password flow: recebe form-urlencoded com username/password. */
    @PostMapping("/login")
    public TokenResponse login(@RequestParam("username") String username,
                               @RequestParam("password") String password,
                               HttpServletRequest http) {
        return authService.login(username, password, http.getRemoteAddr());
    }

    @PostMapping("/refresh")
    public TokenResponse refresh(@RequestParam("refresh_token") String refreshToken) {
        return authService.refresh(refreshToken);
    }

    @GetMapping("/me")
    public User me() {
        return authService.me(currentUser.tokenData().email());
    }

    /** Confirma o e-mail a partir do link enviado (token de uso único). */
    @PostMapping("/verify-email")
    public Map<String, Object> verifyEmail(@RequestParam("token") String token) {
        return authService.verifyEmail(token);
    }

    /** Reenvia o e-mail de confirmação para o usuário logado. */
    @PostMapping("/verify-email/resend")
    public Map<String, Object> resendVerification() {
        return authService.resendVerification(currentUser.tokenData().email());
    }

    /** Sempre responde 200 com a mesma mensagem — não revela e-mails cadastrados. */
    @PostMapping("/forgot-password")
    public Map<String, Object> forgotPassword(@Valid @RequestBody ForgotPasswordRequest request,
                                              HttpServletRequest http) {
        return authService.forgotPassword(request.email(), http.getRemoteAddr());
    }

    @PostMapping("/reset-password")
    public Map<String, Object> resetPassword(@Valid @RequestBody ResetPasswordRequest request) {
        return authService.resetPassword(request.token(), request.newPassword());
    }
}
