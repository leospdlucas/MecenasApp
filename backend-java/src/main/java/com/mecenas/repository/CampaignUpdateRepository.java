package com.mecenas.repository;

import com.mecenas.domain.CampaignUpdate;
import java.util.Collection;
import java.util.List;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

public interface CampaignUpdateRepository extends JpaRepository<CampaignUpdate, String> {

    List<CampaignUpdate> findByCampaignIdOrderByCreatedAtDesc(String campaignId);

    List<CampaignUpdate> findByWorkIdInOrderByCreatedAtDesc(Collection<String> workIds, Pageable pageable);
}
