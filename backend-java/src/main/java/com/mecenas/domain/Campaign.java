package com.mecenas.domain;

import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

@Entity
@Table(name = "campaigns", indexes = @Index(name = "ix_campaigns_work", columnList = "work_id"))
public class Campaign extends BaseEntity {

    public String workId;

    /** Valores monetarios sempre em centavos (R$ 500,00 = 50000). */
    public long metaBrl;
    public long minPledgeBrl = 50000;
    public long raisedBrl = 0;
    public long platformFeeCollectedBrl = 0;

    public Instant deadlineAt;

    @Enumerated(EnumType.STRING)
    public CampaignStatus status = CampaignStatus.ACTIVE;

    public Instant createdAt = Instant.now();
    public int readingWindowDays = 7;
    public int decisionWindowDays = 3;

    /** Tiers de recompensa (estrutura embutida, nunca consultada por dentro -> JSONB). */
    @JdbcTypeCode(SqlTypes.JSON)
    public List<PerkTier> perks = new ArrayList<>();

    /** Perguntas frequentes respondidas pelo criador (embutido -> JSONB). */
    @JdbcTypeCode(SqlTypes.JSON)
    public List<FaqItem> faq = new ArrayList<>();
}
