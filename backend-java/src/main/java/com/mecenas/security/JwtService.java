package com.mecenas.security;

import com.mecenas.common.ApiException;
import io.jsonwebtoken.Claims;
import io.jsonwebtoken.JwtException;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.Instant;
import java.util.Date;
import java.util.List;
import javax.crypto.SecretKey;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;

/**
 * Geracao e validacao de tokens JWT. Payload compativel com o backend Python:
 * {"sub": email, "roles": [...], "type": "access"|"refresh", "exp": ...}
 */
@Service
public class JwtService {

    private final SecretKey key;
    private final Duration accessTokenTtl;
    private final Duration refreshTokenTtl;

    public JwtService(
            @Value("${mecenas.jwt.secret}") String secret,
            @Value("${mecenas.jwt.access-token-minutes}") long accessMinutes,
            @Value("${mecenas.jwt.refresh-token-days}") long refreshDays) {
        if (secret == null || secret.getBytes(StandardCharsets.UTF_8).length < 32) {
            throw new IllegalStateException(
                    "JWT_SECRET_KEY deve ter no minimo 32 caracteres (exigencia do HS256)");
        }
        this.key = Keys.hmacShaKeyFor(secret.getBytes(StandardCharsets.UTF_8));
        this.accessTokenTtl = Duration.ofMinutes(accessMinutes);
        this.refreshTokenTtl = Duration.ofDays(refreshDays);
    }

    public String createAccessToken(String email, List<String> roles) {
        return Jwts.builder()
                .subject(email)
                .claim("roles", roles)
                .claim("type", "access")
                .expiration(Date.from(Instant.now().plus(accessTokenTtl)))
                .signWith(key)
                .compact();
    }

    public String createRefreshToken(String email) {
        return Jwts.builder()
                .subject(email)
                .claim("type", "refresh")
                .expiration(Date.from(Instant.now().plus(refreshTokenTtl)))
                .signWith(key)
                .compact();
    }

    /**
     * Decodifica e valida um token; lanca 401 se invalido, expirado ou do tipo
     * errado (correcao de seguranca: o backend Python aceitava refresh token
     * como access token e vice-versa).
     */
    @SuppressWarnings("unchecked")
    public AuthenticatedUser decodeToken(String token, String expectedType) {
        try {
            Claims claims = Jwts.parser().verifyWith(key).build()
                    .parseSignedClaims(token).getPayload();
            String email = claims.getSubject();
            String type = claims.get("type", String.class);
            if (email == null || !expectedType.equals(type)) {
                throw new ApiException(HttpStatus.UNAUTHORIZED, "Invalid authentication credentials");
            }
            List<String> roles = claims.get("roles", List.class);
            return new AuthenticatedUser(email, roles == null ? List.of() : roles);
        } catch (JwtException e) {
            throw new ApiException(HttpStatus.UNAUTHORIZED, "Invalid authentication credentials");
        }
    }
}
