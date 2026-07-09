package com.mecenas.service;

import com.mecenas.domain.Campaign;
import com.mecenas.domain.CampaignStatus;
import com.mecenas.domain.Pledge;
import com.mecenas.domain.User;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.UserRepository;
import java.time.Instant;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte do sistema de reputacao de helpers.py. */
@Service
@Transactional
public class ReputationService {

    private static final Logger log = LoggerFactory.getLogger(ReputationService.class);

    private static final List<String> LEVEL_ORDER =
            List.of("standard", "bronze", "silver", "gold", "diamond");

    private final PledgeRepository pledgeRepository;
    private final CampaignRepository campaignRepository;
    private final UserRepository userRepository;
    private final NotificationService notificationService;

    public ReputationService(PledgeRepository pledgeRepository,
                             CampaignRepository campaignRepository,
                             UserRepository userRepository,
                             NotificationService notificationService) {
        this.pledgeRepository = pledgeRepository;
        this.campaignRepository = campaignRepository;
        this.userRepository = userRepository;
        this.notificationService = notificationService;
    }

    public String calculateReputationLevel(long totalDonatedBrl, int campaignsFunded) {
        double totalReais = totalDonatedBrl / 100.0;
        if (totalReais >= 50000 && campaignsFunded >= 50) {
            return "diamond";
        } else if (totalReais >= 20000 || campaignsFunded >= 25) {
            return "gold";
        } else if (totalReais >= 5000 || campaignsFunded >= 10) {
            return "silver";
        } else if (totalReais >= 1000 || campaignsFunded >= 3) {
            return "bronze";
        }
        return "standard";
    }

    public Map<String, Object> updateUserReputation(String userId) {
        List<Pledge> pledges = pledgeRepository.findByUserIdAndStatus(userId, "PAID");
        long totalDonated = pledges.stream().mapToLong(p -> p.valorBrl).sum();

        Set<String> fundedCampaigns = new HashSet<>();
        for (Pledge pledge : pledges) {
            if (pledge.campaignId == null || fundedCampaigns.contains(pledge.campaignId)) {
                continue;
            }
            Campaign campaign = campaignRepository.findById(pledge.campaignId).orElse(null);
            if (campaign != null && campaign.status == CampaignStatus.FUNDED) {
                fundedCampaigns.add(pledge.campaignId);
            }
        }
        int campaignsFunded = fundedCampaigns.size();
        String newLevel = calculateReputationLevel(totalDonated, campaignsFunded);

        User user = userRepository.findById(userId).orElse(null);
        String currentLevel = user != null ? user.reputationLevel : "standard";
        int oldIdx = Math.max(LEVEL_ORDER.indexOf(currentLevel), 0);
        int newIdx = Math.max(LEVEL_ORDER.indexOf(newLevel), 0);

        if (user != null) {
            user.reputationLevel = newLevel;
            user.totalDonatedBrl = totalDonated;
            user.campaignsFunded = campaignsFunded;
            user.reputationUpdatedAt = Instant.now();
            userRepository.save(user);
        }
        // Só sobe de nível dispara notificação (nunca "rebaixa" o usuário).
        if (newIdx > oldIdx && !"standard".equals(newLevel)) {
            log.info("Reputação subiu usuário={} {} -> {} (doado={}c campanhas={})",
                    userId, currentLevel, newLevel, totalDonated, campaignsFunded);
            notificationService.notifyLevelUp(userId, newLevel);
        }
        return Map.of("level", newLevel,
                "total_donated_brl", totalDonated,
                "campaigns_funded", campaignsFunded);
    }
}
