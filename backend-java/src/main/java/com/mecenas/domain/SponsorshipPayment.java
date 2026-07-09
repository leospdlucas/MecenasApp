package com.mecenas.domain;

import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

/** Historico de pagamentos mensais de uma patronagem. */
@Entity
@Table(name = "sponsorship_payments", indexes = {
        @Index(name = "ix_payments_sponsorship", columnList = "sponsorship_id"),
        @Index(name = "ix_payments_author", columnList = "author_id")
})
public class SponsorshipPayment extends BaseEntity {

    public String sponsorshipId;
    public String sponsorId;
    public String authorId;
    public long amountBrl;
    public String status = "PAID"; // PAID, FAILED
    public String stripeInvoiceId;
    public Instant paidAt = Instant.now();
}
