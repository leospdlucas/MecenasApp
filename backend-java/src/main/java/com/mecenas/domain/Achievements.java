package com.mecenas.domain;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;

/** Catalogo de conquistas da gamificacao (porte de models.ACHIEVEMENTS). */
public final class Achievements {

    private Achievements() {
    }

    public record Achievement(String id, String name, String description,
                              String icon, int points, String category) {
    }

    public static final Map<String, Achievement> ALL;

    static {
        Map<String, Achievement> m = new LinkedHashMap<>();
        m.put("first_donation", new Achievement("first_donation", "Primeiro Apoio",
                "Fez sua primeira doação", "heart", 50, "donation"));
        m.put("generous_patron", new Achievement("generous_patron", "Mecenas Generoso",
                "Doou mais de R$ 500 no total", "gift", 200, "donation"));
        m.put("super_patron", new Achievement("super_patron", "Super Mecenas",
                "Doou mais de R$ 5.000 no total", "crown", 500, "donation"));
        m.put("social_butterfly", new Achievement("social_butterfly", "Borboleta Social",
                "Seguiu 10 artistas", "users", 100, "engagement"));
        m.put("conversation_starter", new Achievement("conversation_starter", "Iniciador de Conversas",
                "Iniciou 5 conversas com artistas", "message-circle", 75, "engagement"));
        m.put("live_enthusiast", new Achievement("live_enthusiast", "Entusiasta de Lives",
                "Participou de 3 lives", "video", 100, "engagement"));
        m.put("first_work", new Achievement("first_work", "Primeiro Passo",
                "Publicou sua primeira obra", "file-text", 100, "author"));
        m.put("funded_campaign", new Achievement("funded_campaign", "Sonho Realizado",
                "Teve uma campanha 100% financiada", "target", 300, "author"));
        m.put("popular_artist", new Achievement("popular_artist", "Artista Popular",
                "Alcançou 50 seguidores", "star", 250, "author"));
        m.put("verified_identity", new Achievement("verified_identity", "Identidade Verificada",
                "Completou a verificação KYC", "shield-check", 150, "account"));
        m.put("streak_7", new Achievement("streak_7", "Uma Semana Ativa",
                "7 dias consecutivos de atividade", "flame", 70, "streak"));
        m.put("streak_30", new Achievement("streak_30", "Um Mês Dedicado",
                "30 dias consecutivos de atividade", "zap", 300, "streak"));
        m.put("ambassador", new Achievement("ambassador", "Embaixador",
                "Trouxe seu primeiro amigo que apoiou um projeto", "share-2", 150, "engagement"));
        m.put("super_ambassador", new Achievement("super_ambassador", "Super Embaixador",
                "Trouxe 10 amigos que apoiaram projetos", "megaphone", 500, "engagement"));
        ALL = Collections.unmodifiableMap(m);
    }
}
