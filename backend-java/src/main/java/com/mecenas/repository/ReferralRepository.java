package com.mecenas.repository;

import com.mecenas.domain.Referral;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ReferralRepository extends JpaRepository<Referral, String> {

    List<Referral> findByReferrerIdOrderByCreatedAtDesc(String referrerId);

    List<Referral> findByReferrerId(String referrerId);

    Optional<Referral> findByReferrerIdAndReferredUserId(String referrerId, String referredUserId);

    Optional<Referral> findFirstByReferredUserIdAndStatus(String referredUserId, String status);

    /** Conversao atomica (evita converter duas vezes em corrida). */
    @org.springframework.data.jpa.repository.Modifying
    @org.springframework.data.jpa.repository.Query("""
            update Referral r
            set r.status = 'CONVERTED', r.convertedAt = :now,
                r.firstDonationId = :pledgeId, r.firstDonationAmountBrl = :amount
            where r.id = :id and r.status = 'PENDING'
            """)
    int convertPending(@org.springframework.data.repository.query.Param("id") String id,
                       @org.springframework.data.repository.query.Param("now") java.time.Instant now,
                       @org.springframework.data.repository.query.Param("pledgeId") String pledgeId,
                       @org.springframework.data.repository.query.Param("amount") long amount);

    long countByReferrerIdAndStatus(String referrerId, String status);
}
