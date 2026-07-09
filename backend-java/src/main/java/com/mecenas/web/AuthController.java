package com.mecenas.web;

import com.mecenas.domain.User;
import com.mecenas.security.CurrentUserService;
import com.mecenas.service.AuthService;
import com.mecenas.web.dto.RegisterRequest;
import com.mecenas.web.dto.TokenResponse;
import jakarta.validation.Valid;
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
    public TokenResponse register(@Valid @RequestBody RegisterRequest request) {
        return authService.register(request);
    }

    /** Login OAuth2 password flow: recebe form-urlencoded com username/password. */
    @PostMapping("/login")
    public TokenResponse login(@RequestParam("username") String username,
                               @RequestParam("password") String password) {
        return authService.login(username, password);
    }

    @PostMapping("/refresh")
    public TokenResponse refresh(@RequestParam("refresh_token") String refreshToken) {
        return authService.refresh(refreshToken);
    }

    @GetMapping("/me")
    public User me() {
        return authService.me(currentUser.tokenData().email());
    }
}
