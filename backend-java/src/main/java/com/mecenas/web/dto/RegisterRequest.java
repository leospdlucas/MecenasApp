package com.mecenas.web.dto;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;

/** Corpo do POST /auth/register (JSON snake_case: referral_code, source_handle). */
public record RegisterRequest(
        @NotBlank @Email String email,
        @NotBlank String password,
        String role,
        Boolean termsAccepted,
        String referralCode,
        String sourceHandle) {

    public RegisterRequest {
        if (role == null || role.isBlank()) {
            role = "READER";
        }
    }
}
