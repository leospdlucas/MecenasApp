package com.mecenas.web.dto;

import jakarta.validation.constraints.NotBlank;

/** Corpo do POST /auth/reset-password (JSON snake_case: new_password). */
public record ResetPasswordRequest(@NotBlank String token, @NotBlank String newPassword) {
}
