package com.mecenas.domain;

import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

/** Patronagem ativa: sponsor doa mensalmente para um autor (ou campanha). */
@Entity
@Table(name = "sponsorships", indexes = {
        @Index(name = "ix_sponsorships_sponsor", columnList = "sponsor_id"),
        @Index(name = "ix_sponsorships_author", columnList = "author_id"),
        @Index(name = "ix_sponsorships_stripe_sub", columnList = "stripe_subscription_id")
})
public class Sponsorship extends BaseEntity {

    public String sponsorId;
    public String authorId;
    public String tierId;
    public String campaignId;
    public long amountBrlMonthly; // snapshot do tier no momento da assinatura
    public String stripeSubscriptionId;
    public String stripeCustomerId;
    public String stripeCheckoutSessionId;

    @Enumerated(EnumType.STRING)
    public SponsorshipStatus status = SponsorshipStatus.INCOMPLETE;

    public Instant startedAt = Instant.now();
    public Instant canceledAt;
    public Instant currentPeriodEnd;
    public long totalPaidBrl = 0;
}
