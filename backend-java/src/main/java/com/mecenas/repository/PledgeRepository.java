package com.mecenas.repository;

import com.mecenas.domain.Pledge;
import java.time.Instant;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface PledgeRepository extends JpaRepository<Pledge, String> {

    List<Pledge> findByCampaignIdIn(Collection<String> campaignIds);

    List<Pledge> findByCampaignIdInAndStatus(Collection<String> campaignIds, String status);

    long countByStatus(String status);

    long countByUserIdAndStatus(String userId, String status);

    @Query("select coalesce(sum(p.valorBrl), 0) from Pledge p where p.status = 'PAID'")
    long sumPaidTotal();

    /** [count, soma valor, soma taxas] das doacoes pagas desde :start. */
    @Query("""
            select count(p), coalesce(sum(p.valorBrl), 0), coalesce(sum(p.platformFeeBrl), 0)
            from Pledge p where p.status = 'PAID' and p.createdAt >= :start
            """)
    List<Object[]> financialSummarySince(@Param("start") Instant start);

    List<Pledge> findByUserIdAndStatus(String userId, String status);

    List<Pledge> findByCampaignIdAndStatus(String campaignId, String status);

    List<Pledge> findByCampaignIdAndStatusIn(String campaignId, Collection<String> statuses);

    List<Pledge> findByUserId(String userId);

    Optional<Pledge> findByStripeSessionId(String stripeSessionId);

    long countByCampaignIdAndStatus(String campaignId, String status);

    /** Apoiadores distintos (doação PAID) de uma campanha. */
    @Query("select count(distinct p.userId) from Pledge p "
            + "where p.campaignId = :campaignId and p.status = 'PAID'")
    long countBackers(@Param("campaignId") String campaignId);

    /** [campaignId, nº de apoiadores distintos] em lote (evita N+1 na listagem). */
    @Query("select p.campaignId, count(distinct p.userId) from Pledge p "
            + "where p.campaignId in :campaignIds and p.status = 'PAID' group by p.campaignId")
    List<Object[]> countBackersByCampaignIds(@Param("campaignIds") Collection<String> campaignIds);
}
