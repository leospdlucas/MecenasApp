package com.mecenas.web.dto;

/** Resposta de autenticacao: {"access_token": ..., "refresh_token": ..., "token_type": "bearer"} */
public record TokenResponse(String accessToken, String refreshToken, String tokenType) {

    public static TokenResponse of(String accessToken, String refreshToken) {
        return new TokenResponse(accessToken, refreshToken, "bearer");
    }
}
