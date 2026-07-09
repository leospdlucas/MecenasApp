package com.mecenas.repository;

import com.mecenas.domain.SponsorshipPayment;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface SponsorshipPaymentRepository extends JpaRepository<SponsorshipPayment, String> {

    List<SponsorshipPayment> findBySponsorshipIdOrderByPaidAtDesc(String sponsorshipId);

    List<SponsorshipPayment> findByAuthorIdOrderByPaidAtDesc(String authorId);

    @Query("select coalesce(sum(p.amountBrl), 0) from SponsorshipPayment p "
            + "where p.authorId = :authorId and p.status = 'PAID'")
    long sumPaidByAuthor(@Param("authorId") String authorId);
}
