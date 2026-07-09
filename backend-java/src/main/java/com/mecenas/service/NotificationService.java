package com.mecenas.service;

import com.mecenas.domain.Campaign;
import com.mecenas.domain.Follow;
import com.mecenas.domain.Notification;
import com.mecenas.domain.NotificationType;
import com.mecenas.domain.Pledge;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.FollowRepository;
import com.mecenas.repository.NotificationRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import java.util.List;
import java.util.Map;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte do sistema de notificacoes de helpers.py. */
@Service
@Transactional
public class NotificationService {

    private final NotificationRepository notificationRepository;
    private final UserRepository userRepository;
    private final CampaignRepository campaignRepository;
    private final WorkRepository workRepository;
    private final PledgeRepository pledgeRepository;
    private final FollowRepository followRepository;

    public NotificationService(NotificationRepository notificationRepository,
                               UserRepository userRepository,
                               CampaignRepository campaignRepository,
                               WorkRepository workRepository,
                               PledgeRepository pledgeRepository,
                               FollowRepository followRepository) {
        this.notificationRepository = notificationRepository;
        this.userRepository = userRepository;
        this.campaignRepository = campaignRepository;
        this.workRepository = workRepository;
        this.pledgeRepository = pledgeRepository;
        this.followRepository = followRepository;
    }

    public String createNotification(String userId, NotificationType type, String title,
                                     String message, String link, Map<String, Object> data) {
        return createNotification(userId, type.value(), title, message, link, data);
    }

    /** Variante com tipo livre (o Python usava strings fora do enum, ex.: "ambassador_conversion"). */
    public String createNotification(String userId, String type, String title,
                                     String message, String link, Map<String, Object> data) {
        Notification notification = new Notification();
        notification.userId = userId;
        notification.type = type;
        notification.title = title;
        notification.message = message;
        notification.link = link;
        if (data != null) {
            notification.data = data;
        }
        notificationRepository.save(notification);
        return notification.id;
    }

    public void notifyFollowersNewCampaign(String authorId, String workTitle, String campaignId) {
        User author = userRepository.findById(authorId).orElse(null);
        if (author == null) {
            return;
        }
        List<Follow> follows = followRepository.findByFollowedId(authorId);
        for (Follow follow : follows) {
            createNotification(follow.followerId, NotificationType.NEW_CAMPAIGN,
                    "Nova campanha!",
                    author.displayName() + " lançou uma nova campanha: " + workTitle,
                    "/works/" + campaignId,
                    Map.of("campaign_id", campaignId));
        }
    }

    public void notifyCampaignMilestone(String campaignId, int milestone) {
        Campaign campaign = campaignRepository.findById(campaignId).orElse(null);
        if (campaign == null) {
            return;
        }
        Work work = workRepository.findById(campaign.workId).orElse(null);
        if (work == null) {
            return;
        }
        createNotification(work.authorId, NotificationType.CAMPAIGN_MILESTONE,
                "Campanha atingiu " + milestone + "%!",
                "Sua campanha '" + work.titulo + "' atingiu " + milestone + "% da meta!",
                "/works/" + campaign.workId,
                Map.of("campaign_id", campaignId, "milestone", milestone));
        List<Pledge> pledges = pledgeRepository.findByCampaignIdAndStatus(campaignId, "PAID");
        for (Pledge pledge : pledges) {
            createNotification(pledge.userId, NotificationType.CAMPAIGN_MILESTONE,
                    "Campanha atingiu " + milestone + "%!",
                    "A campanha '" + work.titulo + "' que você apoiou atingiu " + milestone + "% da meta!",
                    "/works/" + campaign.workId,
                    Map.of("campaign_id", campaignId, "milestone", milestone));
        }
    }

    public void notifyAchievementUnlocked(String userId, String achievementId,
                                          String achievementName, int points) {
        createNotification(userId, NotificationType.ACHIEVEMENT_UNLOCKED,
                "Conquista desbloqueada!",
                "Você desbloqueou '" + achievementName + "' e ganhou " + points + " pontos!",
                "/achievements",
                Map.of("achievement_id", achievementId, "points", points));
    }

    public void notifyLevelUp(String userId, String newLevel) {
        Map<String, String> levelNames = Map.of(
                "bronze", "Bronze", "silver", "Silver", "gold", "Gold", "diamond", "Diamond");
        String levelDisplay = levelNames.getOrDefault(newLevel,
                newLevel.substring(0, 1).toUpperCase() + newLevel.substring(1));
        createNotification(userId, NotificationType.LEVEL_UP,
                "Você subiu de nível!",
                "Parabéns! Você alcançou o nível " + levelDisplay + "!",
                "/reputation",
                Map.of("new_level", newLevel));
    }

    public void notifyNewFollower(String userId, String followerId) {
        User follower = userRepository.findById(followerId).orElse(null);
        if (follower == null) {
            return;
        }
        createNotification(userId, NotificationType.NEW_FOLLOWER,
                "Novo seguidor!",
                follower.displayName() + " começou a te seguir",
                "/reputation/" + followerId,
                Map.of("follower_id", followerId));
    }

    public void notifyLiveScheduled(String authorId, String liveTitle, String liveId, String scheduledAt) {
        User author = userRepository.findById(authorId).orElse(null);
        if (author == null) {
            return;
        }
        List<Follow> follows = followRepository.findByFollowedId(authorId);
        for (Follow follow : follows) {
            createNotification(follow.followerId, NotificationType.LIVE_SCHEDULED,
                    "Nova live agendada!",
                    author.displayName() + " agendou uma live: " + liveTitle,
                    "/lives",
                    Map.of("live_id", liveId, "scheduled_at", scheduledAt));
        }
    }

    public void notifyFollowersNewWork(String authorId, String workId, String workTitle) {
        User author = userRepository.findById(authorId).orElse(null);
        if (author == null) {
            return;
        }
        List<Follow> follows = followRepository.findByFollowedId(authorId);
        for (Follow follow : follows) {
            createNotification(follow.followerId, NotificationType.NEW_CAMPAIGN,
                    "Nova obra publicada!",
                    author.displayName() + " publicou: " + workTitle,
                    "/works/" + workId,
                    Map.of("work_id", workId));
        }
    }
}
