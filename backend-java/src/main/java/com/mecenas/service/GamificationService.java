package com.mecenas.service;

import com.mecenas.domain.Achievements;
import com.mecenas.domain.Achievements.Achievement;
import com.mecenas.domain.User;
import com.mecenas.repository.FollowRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte da gamificacao (conquistas e streaks) de helpers.py. */
@Service
@Transactional
public class GamificationService {

    private static final Logger log = LoggerFactory.getLogger(GamificationService.class);

    private final UserRepository userRepository;
    private final FollowRepository followRepository;
    private final WorkRepository workRepository;
    private final NotificationService notificationService;

    public GamificationService(UserRepository userRepository,
                               FollowRepository followRepository,
                               WorkRepository workRepository,
                               NotificationService notificationService) {
        this.userRepository = userRepository;
        this.followRepository = followRepository;
        this.workRepository = workRepository;
        this.notificationService = notificationService;
    }

    public List<String> checkAndAwardAchievements(String userId) {
        User user = userRepository.findById(userId).orElse(null);
        if (user == null) {
            return List.of();
        }
        Set<String> current = new HashSet<>(user.achievements);
        List<String> newAchievements = new ArrayList<>();

        // Conquistas de doacao
        double totalDonated = user.totalDonatedBrl / 100.0;
        if (user.campaignsFunded >= 1 && !current.contains("first_donation")) {
            newAchievements.add("first_donation");
        }
        if (totalDonated >= 500 && !current.contains("generous_patron")) {
            newAchievements.add("generous_patron");
        }
        if (totalDonated >= 5000 && !current.contains("super_patron")) {
            newAchievements.add("super_patron");
        }

        // Conquistas sociais
        if (followRepository.countByFollowerId(userId) >= 10 && !current.contains("social_butterfly")) {
            newAchievements.add("social_butterfly");
        }

        // Conquistas de autor
        if (workRepository.countByAuthorId(userId) >= 1 && !current.contains("first_work")) {
            newAchievements.add("first_work");
        }
        if (followRepository.countByFollowedId(userId) >= 50 && !current.contains("popular_artist")) {
            newAchievements.add("popular_artist");
        }

        // Conquistas de conta
        if ("approved".equals(user.kycStatus) && !current.contains("verified_identity")) {
            newAchievements.add("verified_identity");
        }

        // Conquistas de streak
        if (user.streakDays >= 7 && !current.contains("streak_7")) {
            newAchievements.add("streak_7");
        }
        if (user.streakDays >= 30 && !current.contains("streak_30")) {
            newAchievements.add("streak_30");
        }

        if (!newAchievements.isEmpty()) {
            int totalNewPoints = newAchievements.stream()
                    .map(Achievements.ALL::get)
                    .mapToInt(Achievement::points)
                    .sum();
            user.achievements.addAll(newAchievements);
            user.points += totalNewPoints;
            userRepository.save(user);
            log.info("Conquistas desbloqueadas usuário={} {} (+{} pontos)",
                    userId, newAchievements, totalNewPoints);
            for (String achievementId : newAchievements) {
                Achievement achievement = Achievements.ALL.get(achievementId);
                if (achievement != null) {
                    notificationService.notifyAchievementUnlocked(
                            userId, achievementId, achievement.name(), achievement.points());
                }
            }
        }
        return newAchievements;
    }

    public void updateUserStreak(String userId) {
        User user = userRepository.findById(userId).orElse(null);
        if (user == null) {
            return;
        }
        Instant now = Instant.now();
        int currentStreak = user.streakDays;
        if (user.lastActivity != null) {
            LocalDate today = now.atZone(ZoneOffset.UTC).toLocalDate();
            LocalDate lastDay = user.lastActivity.atZone(ZoneOffset.UTC).toLocalDate();
            long daysDiff = ChronoUnit.DAYS.between(lastDay, today);
            if (daysDiff == 0) {
                return;
            } else if (daysDiff == 1) {
                currentStreak += 1;
            } else {
                currentStreak = 1;
            }
        } else {
            currentStreak = 1;
        }
        user.streakDays = currentStreak;
        user.lastActivity = now;
        userRepository.save(user);
        checkAndAwardAchievements(userId);
    }
}
