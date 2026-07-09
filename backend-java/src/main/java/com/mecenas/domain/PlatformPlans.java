package com.mecenas.domain;

import java.util.Map;

/** Taxas da plataforma e limites de plano (porte de models.py). */
public final class PlatformPlans {

    private PlatformPlans() {
    }

    /** Percentual da taxa de plataforma no plano gratuito. */
    public static final int PLATFORM_FEE_FREE_PLAN = 10;
    /** Percentual da taxa de plataforma no plano premium. */
    public static final int PLATFORM_FEE_PREMIUM_PLAN = 0;

    /** Precos do plano de autor, em centavos. */
    public static final Map<String, Long> AUTHOR_PLAN_PRICES = Map.of(
            "monthly", 4900L,
            "annual", 39900L);

    /** Limites do plano gratuito (chaves snake_case como na API Python). */
    public static final Map<String, Object> FREE_PLAN_LIMITS = Map.of(
            "max_campaigns", 3,
            "max_demos_per_work", 5,
            "demo_max_size_mb", 10,
            "cnpj_features_blocked", true);
}
