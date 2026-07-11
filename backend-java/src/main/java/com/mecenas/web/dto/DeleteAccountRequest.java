package com.mecenas.web.dto;

import jakarta.validation.constraints.NotBlank;

/** Corpo do DELETE /users/me — a senha confirma que é o titular pedindo. */
public record DeleteAccountRequest(@NotBlank String password) {
}
