package com.mecenas.repository;

import com.mecenas.domain.Campaign;
import com.mecenas.domain.CampaignStatus;
import java.time.Instant;
import java.util.Collection;
import java.util.List;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface CampaignRepository extends JpaRepository<Campaign, String> {

    List<Campaign> findByStatus(CampaignStatus status);

    List<Campaign> findByStatus(CampaignStatus status, Pageable pageable);

    long countByStatus(CampaignStatus status);

    /** Campanhas vencidas ainda abertas (o job de fechamento processa estas). */
    List<Campaign> findByStatusAndDeadlineAtBefore(CampaignStatus status, Instant deadline);

    /** Incremento atomico do arrecadado (chamado pelo webhook de pagamento). */
    @Modifying
    @Query("update Campaign c set c.raisedBrl = c.raisedBrl + :amount where c.id = :id")
    int incrementRaised(@Param("id") String id, @Param("amount") long amount);

    List<Campaign> findByWorkId(String workId);

    List<Campaign> findByWorkIdIn(Collection<String> workIds);

    long countByWorkIdIn(List<String> workIds);
}
