package com.mecenas.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

/** Atualizacao publicada pelo autor para os apoiadores da campanha. */
@Entity
@Table(name = "campaign_updates", indexes = {
        @Index(name = "ix_updates_campaign", columnList = "campaign_id"),
        @Index(name = "ix_updates_work", columnList = "work_id")
})
public class CampaignUpdate extends BaseEntity {

    public String campaignId;
    public String workId;
    public String authorId;
    public String title;

    @Column(length = 10000)
    public String content;

    public String imageUrl;
    public Instant createdAt = Instant.now();
}
