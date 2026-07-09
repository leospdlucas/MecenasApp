package com.mecenas.domain;

import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

/** Indicacao "Convide um Amigo": quem convidou, quem entrou e conversao. */
@Entity
@Table(name = "referrals", indexes = {
        @Index(name = "ix_referrals_referrer", columnList = "referrer_id"),
        @Index(name = "ix_referrals_referred", columnList = "referred_user_id")
})
public class Referral extends BaseEntity {

    public String referrerId;
    public String referredUserId;
    public String referralCode;
    public String sourceHandle;
    public String status = "PENDING"; // PENDING, CONVERTED
    public Instant createdAt = Instant.now();
    public Instant convertedAt;
    public String firstDonationId;
    public long firstDonationAmountBrl = 0;
}
