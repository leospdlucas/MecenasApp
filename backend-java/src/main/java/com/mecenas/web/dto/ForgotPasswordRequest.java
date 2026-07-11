package com.mecenas.web.dto;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;

/** Corpo do POST /auth/forgot-password. */
public record ForgotPasswordRequest(@NotBlank @Email String email) {
}
