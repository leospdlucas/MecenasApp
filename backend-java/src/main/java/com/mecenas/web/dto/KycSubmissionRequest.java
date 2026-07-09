package com.mecenas.web.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import java.util.Map;

/** Corpo do POST /kyc/submit (JSON snake_case). */
public record KycSubmissionRequest(
        @NotBlank String fullName,
        String cpf,
        String cnpj,
        String companyName,
        String birthDate,
        String phone,
        Map<String, String> address,
        @NotNull Boolean termsAccepted,
        @NotNull Boolean privacyAccepted) {
}
