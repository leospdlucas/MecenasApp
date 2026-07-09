package com.mecenas.repository;

import com.mecenas.domain.Sponsorship;
import com.mecenas.domain.SponsorshipStatus;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;

public interface SponsorshipRepository extends JpaRepository<Sponsorship, String> {

    List<Sponsorship> findBySponsorId(String sponsorId);

    List<Sponsorship> findBySponsorIdOrderByStartedAtDesc(String sponsorId);

    List<Sponsorship> findByTierIdAndStatus(String tierId, SponsorshipStatus status);

    List<Sponsorship> findByAuthorIdAndStatusInOrderByStartedAtDesc(String authorId,
                                                                    Collection<SponsorshipStatus> statuses);

    long countBySponsorIdAndStatus(String sponsorId, SponsorshipStatus status);

    List<Sponsorship> findByAuthorId(String authorId);

    List<Sponsorship> findByAuthorIdAndStatus(String authorId, SponsorshipStatus status);

    Optional<Sponsorship> findByStripeSubscriptionId(String stripeSubscriptionId);

    Optional<Sponsorship> findBySponsorIdAndAuthorIdAndStatus(String sponsorId, String authorId,
                                                              SponsorshipStatus status);

    long countByAuthorIdAndStatus(String authorId, SponsorshipStatus status);

    @org.springframework.data.jpa.repository.Modifying
    @org.springframework.data.jpa.repository.Query(
            "update Sponsorship s set s.totalPaidBrl = s.totalPaidBrl + :amount where s.id = :id")
    int incrementTotalPaid(@org.springframework.data.repository.query.Param("id") String id,
                           @org.springframework.data.repository.query.Param("amount") long amount);
}
