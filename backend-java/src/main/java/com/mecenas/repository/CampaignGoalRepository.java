package com.mecenas.repository;

import com.mecenas.domain.CampaignGoal;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;

public interface CampaignGoalRepository extends JpaRepository<CampaignGoal, String> {

    List<CampaignGoal> findByCampaignIdOrderByOrderAsc(String campaignId);

    Optional<CampaignGoal> findByIdAndCampaignId(String id, String campaignId);

    long deleteByIdAndCampaignId(String id, String campaignId);
}
