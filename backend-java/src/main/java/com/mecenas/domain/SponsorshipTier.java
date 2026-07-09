package com.mecenas.domain;

import jakarta.persistence.CollectionTable;
import jakarta.persistence.Column;
import jakarta.persistence.ElementCollection;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.Index;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;

/** Tier de patronagem recorrente ("Padrinho do Artista") definido pelo autor. */
@Entity
@Table(name = "sponsorship_tiers", indexes = @Index(name = "ix_tiers_author", columnList = "author_id"))
public class SponsorshipTier extends BaseEntity {

    public String authorId;
    public String name;
    public long priceBrlMonthly; // em centavos (R$ 25 = 2500)

    @Column(length = 2000)
    public String description;

    @ElementCollection(fetch = FetchType.EAGER)
    @CollectionTable(name = "sponsorship_tier_perks", joinColumns = @JoinColumn(name = "tier_id"))
    @Column(name = "perk")
    public List<String> perks = new ArrayList<>();

    public boolean isActive = true;
    public String stripePriceId;
    public int sortOrder = 0;
    public Instant createdAt = Instant.now();
}
