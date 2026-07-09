package com.mecenas.web.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.Positive;

/** Corpo do checkout de doacao. O frontend envia camelCase aqui ("amountBrl"). */
public record PledgeCheckoutRequest(
        @JsonProperty("amountBrl") @Positive long amountBrl) {
}
