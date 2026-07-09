package com.mecenas.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

/** Sub-meta de campanha (marcos de arrecadacao com destino especifico). */
@Entity
@Table(name = "campaign_goals", indexes = @Index(name = "ix_goals_campaign", columnList = "campaign_id"))
public class CampaignGoal extends BaseEntity {

    public String campaignId;
    public String title;

    @Column(length = 2000)
    public String description = "";

    public long amountBrl = 0;

    /** "order" e palavra reservada em SQL; coluna renomeada, JSON continua "order". */
    @Column(name = "sort_order")
    public int order = 0;

    public Instant createdAt = Instant.now();
}
