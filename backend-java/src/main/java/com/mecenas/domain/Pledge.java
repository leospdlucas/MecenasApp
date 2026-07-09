package com.mecenas.domain;

import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

@Entity
@Table(name = "pledges", indexes = {
        @Index(name = "ix_pledges_campaign", columnList = "campaign_id"),
        @Index(name = "ix_pledges_user", columnList = "user_id"),
        @Index(name = "ix_pledges_stripe_session", columnList = "stripe_session_id")
})
public class Pledge extends BaseEntity {

    public String campaignId;
    public String userId;

    public long valorBrl;
    public long platformFeeBrl = 0;
    public long authorReceivesBrl = 0;
    public String status = "PENDING"; // PENDING, PAID, FAILED
    public String paymentMethod = "STRIPE_CARD"; // STRIPE_CARD, PIX
    public String stripeSessionId;
    public String asaasPaymentId;
    public Instant createdAt = Instant.now();
}
