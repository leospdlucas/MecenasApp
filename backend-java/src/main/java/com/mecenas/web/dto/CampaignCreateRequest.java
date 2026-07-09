package com.mecenas.web.dto;

import com.mecenas.domain.PerkTier;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Positive;
import java.util.List;

/** Corpo do POST /campaigns (JSON snake_case: work_id, meta_brl, ...). */
public record CampaignCreateRequest(
        @NotBlank String workId,
        @Positive long metaBrl,
        Long minPledgeBrl,
        Integer deadlineDays,
        Integer readingWindowDays,
        Integer decisionWindowDays,
        List<PerkTier> perks) {

    public long minPledgeOrDefault() {
        return minPledgeBrl == null ? 50000 : minPledgeBrl;
    }

    public int deadlineDaysOrDefault() {
        return deadlineDays == null ? 30 : deadlineDays;
    }
}
