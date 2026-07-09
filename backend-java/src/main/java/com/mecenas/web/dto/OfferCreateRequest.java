package com.mecenas.web.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.NotBlank;
import java.util.Map;

/** Corpo do POST /offers. O frontend envia camelCase aqui ("workId", "expiraEm"). */
public record OfferCreateRequest(
        @JsonProperty("workId") @NotBlank String workId,
        @JsonProperty("termos") Map<String, Object> termos,
        @JsonProperty("expiraEm") String expiraEm) {

    public Map<String, Object> termosOrEmpty() {
        return termos == null ? Map.of() : termos;
    }
}
