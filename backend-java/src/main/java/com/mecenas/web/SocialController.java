package com.mecenas.web;

import com.mecenas.domain.ChatMessage;
import com.mecenas.domain.Live;
import com.mecenas.domain.Notification;
import com.mecenas.security.CurrentUserService;
import com.mecenas.service.SocialService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class SocialController {

    private final SocialService socialService;
    private final CurrentUserService currentUser;

    public SocialController(SocialService socialService, CurrentUserService currentUser) {
        this.socialService = socialService;
        this.currentUser = currentUser;
    }

    // ===== Gamificacao =====

    @GetMapping("/achievements")
    public Map<String, Object> listAchievements() {
        return socialService.listAchievements();
    }

    @GetMapping("/users/{userId}/achievements")
    public Map<String, Object> getUserAchievements(@PathVariable String userId) {
        return socialService.getUserAchievements(userId);
    }

    @GetMapping("/leaderboard")
    public Map<String, Object> getLeaderboard(
            @RequestParam(required = false) String category,
            @RequestParam(defaultValue = "20") int limit) {
        return socialService.getLeaderboard(limit);
    }

    @PostMapping("/users/activity")
    public Map<String, Object> registerActivity() {
        return socialService.registerActivity(currentUser.required());
    }

    @GetMapping("/users/{userId}/reputation")
    public Map<String, Object> getUserReputation(@PathVariable String userId) {
        return socialService.getUserReputation(userId);
    }

    // ===== Chat =====

    /** Corpo do POST /chat/send (JSON snake_case: to_user_email, work_id). */
    public record ChatMessageSendRequest(@NotBlank String toUserEmail,
                                         @NotBlank String message,
                                         String workId) {
    }

    @PostMapping("/chat/send")
    public Map<String, Object> sendMessage(@Valid @RequestBody ChatMessageSendRequest request) {
        return socialService.sendMessage(currentUser.required(), request.toUserEmail(),
                request.message(), request.workId());
    }

    @GetMapping("/chat/conversations")
    public List<Map<String, Object>> listConversations() {
        return socialService.listConversations(currentUser.required());
    }

    @GetMapping("/chat/messages/{otherUserId}")
    public List<ChatMessage> getConversationMessages(@PathVariable String otherUserId) {
        return socialService.getConversationMessages(currentUser.required(), otherUserId);
    }

    // ===== Notificacoes =====

    @GetMapping("/notifications")
    public List<Notification> listNotifications(@RequestParam(defaultValue = "50") int limit) {
        return socialService.listNotifications(currentUser.required(), limit);
    }

    @PostMapping("/notifications/{notificationId}/read")
    public Map<String, Object> markRead(@PathVariable String notificationId) {
        return socialService.markNotificationRead(currentUser.required(), notificationId);
    }

    @GetMapping("/notifications/unread/count")
    public Map<String, Object> countUnread() {
        return socialService.countUnread(currentUser.required());
    }

    // ===== Matching =====

    @PostMapping("/works/{workId}/preferences")
    public Map<String, Object> setWorkPreferences(@PathVariable String workId,
                                                  @RequestBody Map<String, Object> preferences) {
        return socialService.setWorkPreferences(currentUser.required(), workId, preferences);
    }

    @PostMapping("/partners/interests")
    public Map<String, Object> setPartnerInterests(@RequestBody Map<String, Object> interests) {
        return socialService.setPartnerInterests(currentUser.required(), interests);
    }

    @GetMapping("/matching/suggestions")
    public List<Map<String, Object>> getMatchingSuggestions() {
        return socialService.getMatchingSuggestions(currentUser.required());
    }

    // ===== Lives =====

    /** Parametros via query string, como no Python. */
    @PostMapping("/lives/create")
    public Map<String, Object> createLive(
            @RequestParam String title,
            @RequestParam String description,
            @RequestParam String platform,
            @RequestParam String link,
            @RequestParam("scheduled_at") String scheduledAt,
            @RequestParam(name = "work_id", required = false) String workId) {
        return socialService.createLive(currentUser.required(), title, description,
                platform, link, scheduledAt, workId);
    }

    @GetMapping("/lives")
    public List<Live> listLives(
            @RequestParam(name = "upcoming_only", defaultValue = "true") boolean upcomingOnly) {
        return socialService.listLives(upcomingOnly);
    }

    @PostMapping("/lives/{liveId}/register")
    public Map<String, Object> registerForLive(@PathVariable String liveId) {
        return socialService.registerForLive(currentUser.required(), liveId);
    }
}
